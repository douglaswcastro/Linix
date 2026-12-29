"""Tradução da interface e do catálogo. O português é a origem e também a chave.

linix.sh detecta o idioma do sistema e exporta LINIX_IDIOMA; aqui só se lê."""
import os
import re
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "dados" / "idiomas"
ARQUIVOS = ("interface.tsv", "catalogo.tsv")  # terminal.tsv é do shell
TRADUZIDOS = ("en", "es")
# Só o que estiver na lista vira caminho: a variável vem do ambiente.
IDIOMA = os.environ.get("LINIX_IDIOMA") if os.environ.get("LINIX_IDIOMA") in TRADUZIDOS else "pt"


def desescapar(texto):
    """No TSV, "\\n" é quebra de linha e "\\\\" é uma barra invertida."""
    return re.sub(r"\\([n\\])", lambda a: "\n" if a[1] == "n" else "\\", texto)


def pares(caminho):
    """(português, tradução) de cada linha do TSV; "#" no começo é comentário."""
    try:
        texto = caminho.read_text(encoding="utf-8")
    except (OSError, UnicodeError):  # ausente ou danificado: fica em português
        return
    for linha in texto.split("\n"):
        if linha and not linha.startswith("#") and "\t" in linha:
            chave, traducao = linha.split("\t", 1)
            yield desescapar(chave), desescapar(traducao)


def carregar(idioma, pasta=PASTA):
    if idioma not in TRADUZIDOS:
        return {}
    return {chave: traducao for nome in ARQUIVOS for chave, traducao in pares(pasta / idioma / nome) if traducao}


_TRADUCOES = carregar(IDIOMA)


def t(texto, /, **campos):  # com a "/", um campo também pode se chamar "texto"
    """Tradução de texto, ou ele mesmo. Com campos, preenche os "{campo}"."""
    traducao = _TRADUCOES.get(texto, texto)
    if not campos:
        return traducao
    try:
        return traducao.format(**campos)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):  # tradução com marcador errado
        return texto.format(**campos)
