#!/usr/bin/env python3
"""Baixa para dados/icones/ o ícone de cada item do catálogo que ainda não tem um.

Uso: dev/baixar-icones.py [categoria/id ...]   (com ids, baixa de novo)

Itens com "flatpak:" usam o ícone do Flathub sem precisar de nada aqui. Os demais
estão em ORIGENS. Ajustes do sistema não têm marca: use "icone: nome-symbolic"."""
import json
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
sys.dont_write_bytecode = True
from catalogo import Catalogo  # noqa: E402

DESTINO = RAIZ / "dados" / "icones"
SIMPLE = "https://cdn.jsdelivr.net/npm/simple-icons"
VERSAO_SIMPLE = "16.41.0"
CRUS = "https://raw.githubusercontent.com"

# (tipo, valor): flathub = id; simples = nome[@versão] no Simple Icons; deb = pacote do Ubuntu; url = endereço
ORIGENS = {
    "aparencia/gnome-ajustes": ("deb", "gnome-tweaks"),
    "desenvolvimento/android-studio": ("flathub", "com.google.AndroidStudio"),
    "desenvolvimento/basico": ("simples", "git"),
    "desenvolvimento/bun": ("simples", "bun"),
    "desenvolvimento/claude-code": ("simples", "claudecode"),
    "desenvolvimento/cursor": ("simples", "cursor"),
    "desenvolvimento/distrobox": ("simples", "distrobox"),
    "desenvolvimento/docker": ("simples", "docker"),
    "desenvolvimento/dotnet": ("simples", "dotnet"),
    "desenvolvimento/github-cli": ("simples", "github"),
    "desenvolvimento/go": ("simples", "go"),
    "desenvolvimento/intellij": ("flathub", "com.jetbrains.IntelliJ-IDEA-Ultimate"),
    "desenvolvimento/java": ("simples", "openjdk"),
    "desenvolvimento/kubectl": ("simples", "kubernetes"),
    "desenvolvimento/neovim": ("flathub", "io.neovim.nvim"),
    "desenvolvimento/node": ("simples", "nodedotjs"),
    "desenvolvimento/ollama": ("simples", "ollama"),
    "desenvolvimento/php": ("simples", "php"),
    "desenvolvimento/podman": ("simples", "podman"),
    "desenvolvimento/postgresql": ("simples", "postgresql"),
    "desenvolvimento/pycharm": ("flathub", "com.jetbrains.PyCharm-Professional"),
    "desenvolvimento/python": ("simples", "python"),
    "desenvolvimento/redis": ("simples", "redis"),
    "desenvolvimento/rust": ("simples", "rust"),
    "desenvolvimento/virt-manager": ("flathub", "org.virt_manager.virt-manager"),
    "desenvolvimento/vscode": ("flathub", "com.visualstudio.code"),
    "desenvolvimento/zsh": ("simples", "zsh"),
    "drivers/amd": ("simples", "amd"),
    "drivers/nvidia": ("simples", "nvidia"),
    "escritorio/libreoffice": ("flathub", "org.libreoffice.LibreOffice"),
    "escritorio/okular": ("flathub", "org.kde.okular"),
    "escritorio/thunderbird": ("flathub", "org.mozilla.Thunderbird"),
    "internet/anydesk": ("flathub", "com.anydesk.Anydesk"),
    # A marca saiu das versões novas do Simple Icons.
    "internet/chatgpt": ("simples", "openai@15.0.0"),
    "internet/chrome": ("flathub", "com.google.Chrome"),
    "internet/edge": ("flathub", "com.microsoft.Edge"),
    "internet/qbittorrent": ("flathub", "org.qbittorrent.qBittorrent"),
    "internet/signal": ("flathub", "org.signal.Signal"),
    "jogos/battlenet": ("simples", "battledotnet"),
    "jogos/ea-app": ("simples", "ea"),
    "jogos/epic-games": ("simples", "epicgames"),
    "jogos/mangohud": ("flathub", "io.github.benjamimgois.goverlay"),
    "jogos/steam": ("flathub", "com.valvesoftware.Steam"),
    "jogos/ubisoft-connect": ("simples", "ubisoft"),
    "jogos/wine": ("flathub", "org.winehq.Wine"),
    "multimidia/audacity": ("flathub", "org.audacityteam.Audacity"),
    "multimidia/davinci-resolve": ("simples", "davinciresolve"),
    "multimidia/gimp": ("flathub", "org.gimp.GIMP"),
    "multimidia/inkscape": ("flathub", "org.inkscape.Inkscape"),
    "multimidia/spotify": ("flathub", "com.spotify.Client"),
    "multimidia/vlc": ("flathub", "org.videolan.VLC"),
    "sistema/bleachbit": ("flathub", "org.bleachbit.BleachBit"),
    "sistema/firewall": ("deb", "gufw"),
    "sistema/timeshift": ("deb", "timeshift"),
    "utilitarios/btop": ("deb", "btop"),
    "utilitarios/gparted": ("deb", "gparted-common"),
    "utilitarios/remmina": ("flathub", "org.remmina.Remmina"),
    "utilitarios/synaptic": ("deb", "synaptic"),
    "craft/artcraft": ("url", f"{CRUS}/storytold/artcraft/main/crates/desktop/artcraft/icons/128x128.png"),
    "craft/solidcraft": ("url", f"{CRUS}/tangency-labs/solidcraft/main/assets/icons/app/linux/exports/hicolor/128x128/apps/io.tangencylabs.solidcraft.png"),
    "craft/mailcraft": ("url", f"{CRUS}/UCS-Care-Group/mailcraft/main/assets/app-icon/hicolor/128x128/apps/io.github.billsecond.mailcraft.png"),
    "craft/notecraft": ("url", "https://getartcraft.com/launcher-app-icons/notecraft-d0f570ddb8d9509760631a429bd14b2fa9ebc71bbfeb8321d6d11747cf4676c9.png"),
}


def baixar(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "linix-icones"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return resposta.read()


def flathub(ident):
    return baixar(json.loads(baixar(f"https://flathub.org/api/v2/appstream/{ident}"))["icon"])


def simples(nome):
    """Glifo branco sobre um quadrado com a cor da marca."""
    nome, _, versao = nome.partition("@")
    base = f"{SIMPLE}@{versao or VERSAO_SIMPLE}"
    # Até a versão 15 não há "slug" nos dados.
    cores = {i.get("slug", i["title"].lower()): i["hex"] for i in json.loads(baixar(f"{base}/data/simple-icons.json"))}
    svg = baixar(f"{base}/icons/{nome}.svg").decode()
    traco = svg.split(' d="', 1)[1].split('"', 1)[0]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 44 44">'
            f'<rect width="44" height="44" rx="11" fill="#{cores[nome]}"/>'
            f'<path transform="translate(10 10)" fill="#fff" d="{traco}"/></svg>\n').encode()


def deb(pacote):
    """Maior ícone de até 128 px (ou o SVG) dentro do pacote do Ubuntu; não instala nada."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["apt-get", "download", pacote], cwd=d, check=True, capture_output=True)
        subprocess.run(["dpkg-deb", "-x", str(next(Path(d).glob("*.deb"))), f"{d}/x"], check=True)
        achados = [a for a in Path(d, "x/usr/share").rglob("*") if a.is_file() and not a.is_symlink()
                   and a.suffix in (".png", ".svg") and "symbolic" not in a.name
                   and ("/icons/hicolor/" in str(a) or "/pixmaps/" in str(a))
                   and pacote.removesuffix("-common").split("-")[-1] in a.name.lower()]

        def nota(a):
            tamanho = a.parent.parent.name.split("x")[0]
            return 1000 if a.suffix == ".svg" else int(tamanho) if tamanho.isdigit() and int(tamanho) <= 128 else 1
        return max(achados, key=nota).read_bytes()


def obter(item):
    if item.id in ORIGENS:
        tipo, valor = ORIGENS[item.id]
        return {"flathub": flathub, "simples": simples, "deb": deb, "url": baixar}[tipo](valor)
    if "flatpak" in item.meta:
        return flathub(item.meta["flatpak"])
    if item.meta.get("github", "").startswith("storytold/"):
        repo, pacote = item.meta["github"].split()
        return baixar(f"{CRUS}/{repo}/HEAD/assets/app-icon/hicolor/128x128/apps/ai.storyteller.{pacote}.png")
    raise LookupError("sem origem: acrescente em ORIGENS ou use um ícone -symbolic")


def main(pedidos):
    DESTINO.mkdir(exist_ok=True)
    falhas = 0
    for item in Catalogo().itens.values():
        if pedidos and item.id not in pedidos or item.icone_simbolico or (item.icone_proprio and not pedidos):
            continue
        try:
            dados = obter(item)
            if dados.startswith(b"\x89PNG"):
                extensao = "png"
            elif b"<svg" in dados[:2000]:
                extensao = "svg"
            else:
                raise ValueError("formato desconhecido")
        except Exception as e:  # mostra todas as falhas de uma vez
            print(f"✖ {item.id}: {e!r}")
            falhas += 1
            continue
        for antigo in DESTINO.glob(f"{item.nome_icone}.*"):
            antigo.unlink()
        (DESTINO / f"{item.nome_icone}.{extensao}").write_bytes(dados)
        print(f"✔ {item.id} ({len(dados) // 1024} KB)")
    return falhas > 0


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
