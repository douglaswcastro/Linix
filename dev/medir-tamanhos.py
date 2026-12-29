#!/usr/bin/env python3
"""Atualiza dados/tamanhos.json com o espaço aproximado (MB) que cada item ocupa.

Uso: dev/medir-tamanhos.py    Rode de vez em quando; não instala nada.
APT: o que o apt diz que ocuparia nesta máquina, com as dependências que faltam.
Flatpak: só o aplicativo, sem o ambiente (runtime) compartilhado."""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
sys.dont_write_bytecode = True
from catalogo import Catalogo  # noqa: E402

# Itens com instalar() próprio: pacotes do APT que representam o que eles trazem.
APT = {
    "desenvolvimento/claude-code": "claude-desktop",
    "desenvolvimento/docker": "docker.io docker-compose-v2", "desenvolvimento/dotnet": "dotnet-sdk-10.0",
    "desenvolvimento/github-cli": "gh", "desenvolvimento/node": "nodejs", "desenvolvimento/vscode": "code",
    "desenvolvimento/zsh": "zsh", "jogos/steam": "steam-installer", "jogos/wine": "wine winetricks",
    "internet/onedriver": "onedriver",
    "aparencia/papirus": "papirus-icon-theme", "sistema/firewall": "ufw gufw", "sistema/bateria": "tlp",
}
DEB = {
    "internet/chrome": "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb",
    "desenvolvimento/cursor": "https://api2.cursor.sh/updates/download/golden/linux-x64-deb/cursor/latest",
    "jogos/epic-games": "https://launcher-public-service-prod06.ol.epicgames.com/launcher/api/installer/"
                        "download/EpicGamesLauncher-x86_64.deb",
    "internet/chatgpt": "https://persistent.oaistatic.com/codex-app-prod/linux/deb/latest/chatgpt_amd64.deb",
    "internet/edge": "https://go.microsoft.com/fwlink?linkid=2149051",
}
# Repositórios de terceiros: (lista de pacotes, pacote). O apt desta máquina pode não os conhecer.
REPO = {
    "internet/anydesk": ("https://deb.anydesk.com/dists/all/main/binary-amd64/Packages", "anydesk"),
    "internet/signal": ("https://updates.signal.org/desktop/apt/dists/xenial/main/binary-amd64/Packages",
                        "signal-desktop"),
}
# Sem fonte que dê para consultar: as lojas e o Proton baixam o resto ao instalar.
# Bun e Ollama vêm de instaladores próprios: valor do pacote amd64 descompactado, sem o extra de placa AMD.
# Bottles, GE-Proton e steamrt4 (2887 MB) são das três lojas com Proton e não podem contar três vezes:
# entram só no EA app. Por isso o "confirmar" das outras avisa dos 3 GB.
FIXOS = {"jogos/ea-app": 4490, "jogos/ubisoft-connect": 1200, "jogos/battlenet": 1500,
         "desenvolvimento/bun": 159, "desenvolvimento/ollama": 2760}
UNIDADE = {"B": 1e-6, "kB": 1e-3, "MB": 1, "GB": 1e3}


def baixar(url, **cabecalhos):
    pedido = urllib.request.Request(url, headers={"User-Agent": "linix-tamanhos", **cabecalhos})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return r.read()


def rodar(*comando):
    r = subprocess.run(comando, capture_output=True, text=True, env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
    return r.stdout


def apt(pacotes):
    saida = rodar("apt-get", "install", "-o", "Debug::NoLocking=1", "--assume-no", *pacotes.split())
    achado = re.search(r"([\d.,]+) (B|kB|MB|GB) of additional disk space", saida)
    mb = float(achado[1].replace(",", "")) * UNIDADE[achado[2]] if achado else 0
    proprio = sum(int(t) for p in pacotes.split()
                  for t in re.findall(r"^Installed-Size: (\d+)", rodar("apt-cache", "show", "--no-all-versions", p), re.M))
    return max(mb, proprio / 1000)


def deb(url):
    """Lê o Installed-Size do começo do .deb, sem baixar o pacote inteiro."""
    dados = baixar(url, Range="bytes=0-400000")
    i = dados.index(b"control.tar")
    tamanho = int(dados[i + 48:i + 58])
    # tar sem indicar o compressor: ele não adivinha lendo de um cano
    opcao = {b"xz": "-J", b"gz": "-z", b"zst": "--zstd"}[dados[i:i + 16].strip(b" /").rsplit(b".", 1)[1]]
    texto = subprocess.run(["tar", opcao, "-xO", "--wildcards", "*control"], input=dados[i + 60:i + 60 + tamanho],
                           capture_output=True).stdout.decode()
    return int(re.search(r"^Installed-Size: (\d+)", texto, re.M)[1]) / 1000


def repo(lista, pacote):
    """Installed-Size da maior versão estável publicada."""
    achados = []
    for bloco in baixar(lista).decode().split("\n\n"):
        campos = dict(re.findall(r"^([\w-]+): (.*)$", bloco, re.M))
        if campos.get("Package") == pacote and "~" not in campos["Version"]:
            achados.append(([int(n) for n in re.findall(r"\d+", campos["Version"])], int(campos["Installed-Size"])))
    return max(achados)[1] / 1000


def github(alvo):
    base = f"https://github.com/{alvo.split()[0]}/releases/latest/download/"
    nome = re.search(r"[ *]([\w.+-]+-linux-x86_64\.deb)$", baixar(base + "SHA256SUMS.txt").decode(), re.M)[1]
    return deb(base + nome)


def snap(nome):
    d = json.loads(baixar(f"https://api.snapcraft.io/v2/snaps/info/{nome.split()[0]}?fields=download",
                          **{"Snap-Device-Series": "16"}))
    return next(c["download"]["size"] for c in d["channel-map"] if c["channel"]["risk"] == "stable") / 1e6


def medir(item):
    if item.id in FIXOS:
        return FIXOS[item.id]
    if item.id in APT:
        return apt(APT[item.id])
    if item.id in DEB:
        return deb(DEB[item.id])
    if item.id in REPO:
        return repo(*REPO[item.id])
    total = 0
    if "apt" in item.meta:
        total += apt(item.meta["apt"])
    if "flatpak" in item.meta:
        total += json.loads(baixar(f"https://flathub.org/api/v2/summary/{item.meta['flatpak']}"))["installed_size"] / 1e6
    if "snap" in item.meta:
        total += snap(item.meta["snap"])
    if "github" in item.meta:
        total += github(item.meta["github"])
    return total


def main():
    arquivo = RAIZ / "dados" / "tamanhos.json"
    antigos = json.loads(arquivo.read_text()) if arquivo.exists() else {}
    novos = {}
    for item in sorted(Catalogo().itens.values(), key=lambda i: i.id):
        if item.acao:
            continue
        try:
            mb = round(medir(item))
        except Exception as e:  # um site fora do ar não pode apagar a medida anterior
            print(f"✖ {item.id}: {e!r}", file=sys.stderr)
            mb = antigos.get(item.id, 0)
        if mb:
            novos[item.id] = mb
    arquivo.write_text(json.dumps(novos, indent=1) + "\n")
    print(f"{len(novos)} itens medidos")


if __name__ == "__main__":
    main()
