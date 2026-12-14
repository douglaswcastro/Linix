"""O que o Linix guarda entre execuções: registros e o aviso de versão nova."""
import os
import platform
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from catalogo import RAIZ

VERSAO = (RAIZ / "VERSAO").read_text().strip()
ULTIMA = "https://github.com/douglaswcastro/Linix/releases/latest"
MAXIMO_REGISTROS = 30


def _pasta(variavel, padrao):
    return Path(os.environ.get(variavel) or Path.home() / padrao) / "linix"


def pasta_registros():
    pasta = _pasta("XDG_STATE_HOME", ".local/state") / "registros"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def montar_registro(titulo, acao, itens, texto):
    """Texto pronto para colar num pedido de ajuda, sem o nome do usuário."""
    try:
        sistema = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
    except OSError:
        sistema = "Linux"
    cabecalho = (f"Linix {VERSAO} · {sistema} · {platform.machine()}\n"
                 f"{datetime.now():%d/%m/%Y %H:%M} · {acao}: {', '.join(itens)}\nResultado: {titulo}\n{'-' * 60}\n")
    return cabecalho + texto.strip().replace(str(Path.home()), "~") + "\n"


def salvar_registro(conteudo):
    pasta = pasta_registros()
    arquivo = pasta / f"{datetime.now():%Y-%m-%d_%H-%M-%S}.txt"
    arquivo.write_text(conteudo, encoding="utf-8")
    arquivo.chmod(0o600)
    for antigo in sorted(pasta.glob("*.txt"))[:-MAXIMO_REGISTROS]:
        antigo.unlink()
    return arquivo


def _numeros(versao):
    return tuple(int(n) for n in versao.split("."))


def versao_nova(atual=VERSAO):
    """Número da versão publicada, se for maior que a atual. Consulta no máximo uma vez por dia."""
    if (RAIZ / ".git").exists():
        return None  # rodando do código: quem atualiza é o git
    guardado = _pasta("XDG_CACHE_HOME", ".cache") / "ultima-versao"
    try:
        if not guardado.exists() or time.time() - guardado.stat().st_mtime > 86400:
            pedido = urllib.request.Request(ULTIMA, method="HEAD", headers={"User-Agent": "linix"})
            with urllib.request.urlopen(pedido, timeout=10) as resposta:
                achada = resposta.url.rsplit("/v", 1)[1]
            _numeros(achada)
            guardado.parent.mkdir(parents=True, exist_ok=True)
            guardado.write_text(achada)
        achada = guardado.read_text().strip()
        return achada if _numeros(achada) > _numeros(atual) else None
    except (OSError, ValueError, IndexError):
        return None  # sem internet ou resposta estranha: tenta de novo na próxima vez
