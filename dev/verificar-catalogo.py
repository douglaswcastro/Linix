#!/usr/bin/env python3
"""Confere se tudo o que o catálogo instala ainda existe na origem. Não instala nada.

Uso: dev/verificar-catalogo.py [versão do Ubuntu]    (padrão: 26.04; usa o docker para consultar o APT)
Escreve os problemas em Markdown e sai com 1 se houver algum."""
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
sys.dont_write_bytecode = True
from catalogo import Catalogo  # noqa: E402


def pacotes_apt(versao):
    """Pacotes que existem num Ubuntu limpo dessa versão, com i386 (a Steam precisa)."""
    roteiro = ("dpkg --add-architecture i386; apt-get update -qq >&2 && apt-cache dumpavail | "
               "sed -n 's/^Package: //p'")
    saida = subprocess.run(["docker", "run", "--rm", f"ubuntu:{versao}", "sh", "-c", roteiro],
                           check=True, stdout=subprocess.PIPE, text=True).stdout
    nomes = set(saida.split())
    if len(nomes) < 10000:
        sys.exit("A lista de pacotes do Ubuntu veio incompleta; nada foi conferido.")
    return nomes


def problema(url, **cabecalhos):
    """Texto do problema, ou None. Só acusa o que sumiu: recusa a robôs (403, 429) não conta."""
    for tentativa in range(3):
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": "linix-catalogo", **cabecalhos})
            with urllib.request.urlopen(pedido, timeout=30):
                return None
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return f"erro {e.code}"
            if e.code < 500:
                return None
            motivo = f"erro {e.code}"
        except OSError as e:
            motivo = f"sem resposta ({getattr(e, 'reason', e)})"
        time.sleep(5 * tentativa + 5)
    return motivo


def links(script):
    """Links fixos do script. Os incompletos e os de repositório APT ficam para o teste de instalação."""
    for linha in script.read_text(encoding="utf-8").splitlines():
        if re.search(r"^\s*#|deb \[|^\s*base=", linha):
            continue
        for url in re.findall(r"https://[^\s\"')]+", linha):
            if "$" not in url:
                yield url


def conferir(item, apt):
    falhas = [f"pacote APT `{p}` não existe" for p in item.meta.get("apt", "").split() if p not in apt]
    alvos = [(f"Flatpak `{p}`", f"https://flathub.org/api/v2/summary/{p}", {})
             for p in item.meta.get("flatpak", "").split()]
    if "snap" in item.meta:
        nome = item.meta["snap"].split()[0]
        alvos.append((f"Snap `{nome}`", f"https://api.snapcraft.io/v2/snaps/info/{nome}", {"Snap-Device-Series": "16"}))
    if "extensao" in item.meta:
        uuid = item.meta["extensao"]
        alvos.append((f"extensão `{uuid}`", f"https://extensions.gnome.org/extension-info/?uuid={uuid}", {}))
    if "github" in item.meta:
        repo = item.meta["github"].split()[0]
        alvos.append((f"release de `{repo}`", f"https://github.com/{repo}/releases/latest/download/SHA256SUMS.txt", {}))
    alvos += [(url, url, {}) for url in links(RAIZ / "scripts" / f"{item.id}.sh")]
    for nome, url, cabecalhos in alvos:
        motivo = problema(url, **cabecalhos)
        if motivo:
            falhas.append(f"{nome}: {motivo}")
    return [f"- **{item.nome}** (`{item.id}`): {f}" for f in falhas]


def main():
    versao = sys.argv[1] if len(sys.argv) > 1 else "26.04"
    apt = pacotes_apt(versao)
    itens = [i for i in Catalogo().itens.values()]
    with ThreadPoolExecutor(6) as grupo:
        falhas = [f for lista in grupo.map(lambda i: conferir(i, apt), itens) for f in lista]
    if falhas:
        print(f"Estes itens não devem instalar no Ubuntu {versao}:\n")
        print("\n".join(falhas))
        return 1
    print(f"{len(itens)} itens conferidos no Ubuntu {versao}, nenhum problema.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
