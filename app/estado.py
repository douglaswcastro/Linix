"""O que o Linix guarda entre execuções. Também consulta se há versão nova."""
import os
import platform
import urllib.request
from datetime import datetime
from pathlib import Path

from catalogo import RAIZ
from idioma import t

VERSAO = (RAIZ / "VERSAO").read_text().strip()
ULTIMA = "https://github.com/douglaswcastro/Linix/releases/latest"
MAXIMO_REGISTROS = 30


def _pasta(variavel, padrao):
    return Path(os.environ.get(variavel) or Path.home() / padrao) / "linix"


def pasta_estado():
    return _pasta("XDG_STATE_HOME", ".local/state")


def pasta_registros():
    pasta = pasta_estado() / "registros"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def montar_registro(titulo, acao, itens, texto):
    """Texto pronto para colar num pedido de ajuda, sem o nome do usuário."""
    try:
        sistema = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
    except OSError:
        sistema = "Linux"
    acoes = {"instalar": t("instalar"), "remover": t("remover")}
    cabecalho = (f"Linix {VERSAO} · {sistema} · {platform.machine()}\n"
                 f"{datetime.now().strftime(t('%d/%m/%Y %H:%M'))} · {acoes.get(acao, acao)}: {', '.join(itens)}\n"
                 + t("Resultado: {titulo}", titulo=titulo) + f"\n{'-' * 60}\n")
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
    """Número da versão publicada, se for maior que a atual. Consulta a cada abertura da janela."""
    if (RAIZ / ".git").exists():
        return None  # rodando do código: quem atualiza é o git
    try:
        pedido = urllib.request.Request(ULTIMA, method="HEAD", headers={"User-Agent": "linix"})
        with urllib.request.urlopen(pedido, timeout=10) as resposta:
            achada = resposta.url.rsplit("/v", 1)[1]
        return achada if _numeros(achada) > _numeros(atual) else None
    except (OSError, ValueError, IndexError):
        return None  # sem internet ou resposta estranha: tenta de novo na próxima vez
