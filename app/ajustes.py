"""Backup da aparência e dos ajustes do GNOME. Sem nada de interface, para poder ser testado.

O arquivo é um perfil comum seguido de linhas "#@ esquema chave valor", com o valor no formato
GVariant; sem valor, o ajuste volta ao padrão. Ele pode vir de qualquer lugar: só entra o que
está em PERMITIDOS e passa pela validação."""
import math
import re
from datetime import datetime

from gi.repository import Gio, GLib

from catalogo import ler_texto
from estado import pasta_estado
from temas import INTERFACE, SHELL, Aparencia, _ajustes, _ajustes_do_painel, disponivel

TOUCHPAD = "org.gnome.desktop.peripherals.touchpad"

# De fora de propósito: teclado, bloqueio de tela, atalhos, extensões ligadas e papel de parede.
PERMITIDOS = {
    INTERFACE: (*Aparencia.CHAVES, "clock-format", "clock-show-date", "clock-show-seconds", "clock-show-weekday",
                "show-battery-percentage", "enable-hot-corners", "enable-animations", "cursor-size"),
    "org.gnome.desktop.wm.preferences": ("button-layout",),
    TOUCHPAD: ("tap-to-click", "natural-scroll", "speed", "send-events"),
    "org.gnome.desktop.peripherals.mouse": ("natural-scroll", "speed", "accel-profile"),
    "org.gnome.settings-daemon.plugins.color": (
        "night-light-enabled", "night-light-temperature", "night-light-schedule-automatic",
        "night-light-schedule-from", "night-light-schedule-to"),
    "org.gnome.mutter": ("dynamic-workspaces", "edge-tiling", "center-new-windows", "workspaces-only-on-primary"),
    "org.gnome.shell.extensions.dash-to-dock": (
        "dock-position", "extend-height", "dock-fixed", "dash-max-icon-size", "click-action"),
    "org.gnome.nautilus.preferences": ("default-folder-viewer",),
    "org.gnome.shell": ("favorite-apps",),
    SHELL: ("name",),
}

MAXIMO_LISTA = 100
MAXIMO_ANTERIORES = 10
TEXTO = re.compile(r"[\w .,:+-]{0,100}")
FONTE = re.compile(r"[\w .,:+@=-]{0,100}")  # "Ubuntu Sans 11 @wght=500"
CHAVES_DE_FONTE = ("font-name", "monospace-font-name")
# Limites mais estreitos que os do sistema, para a tela continuar usável.
FAIXAS = {
    "text-scaling-factor": (0.8, 2.0), "cursor-size": (16, 96), "dash-max-icon-size": (16, 128),
    "night-light-temperature": (1000, 10000), "night-light-schedule-from": (0, 24),
    "night-light-schedule-to": (0, 24),
}
# "disabled" deixaria a pessoa sem ponteiro.
ACEITOS = {"send-events": ("enabled", "disabled-on-external-mouse")}


def _abrir(esquema):
    return _ajustes_do_painel() if esquema == SHELL else _ajustes(esquema)


def _serve(chave, valor):
    if isinstance(valor, str):
        formato = FONTE if chave in CHAVES_DE_FONTE else TEXTO
        return bool(formato.fullmatch(valor)) and (chave not in ACEITOS or valor in ACEITOS[chave])
    if isinstance(valor, list):
        return len(valor) <= MAXIMO_LISTA and all(isinstance(v, str) and TEXTO.fullmatch(v) for v in valor)
    if not isinstance(valor, (bool, int, float)) or not math.isfinite(valor):
        return False
    minimo, maximo = FAIXAS.get(chave, (-math.inf, math.inf))
    return minimo <= valor <= maximo


def exportar(fora=None):
    """Linhas "#@" com os ajustes atuais; sem GNOME, nenhuma.

    O que não seria aceito na volta não entra, e a chave é anotada na lista "fora"."""
    linhas, fora = [], [] if fora is None else fora
    if not disponivel():
        return linhas
    for esquema, chaves in PERMITIDOS.items():
        ajustes = _abrir(esquema)
        for chave in chaves:
            if not ajustes or not ajustes.props.settings_schema.has_key(chave):
                continue
            valor = ajustes.get_user_value(chave)
            if valor is not None and valor.get_type_string() == "as":  # um id estranho não leva a lista junto
                todos = valor.unpack()
                bons = [v for v in todos if TEXTO.fullmatch(v)][:MAXIMO_LISTA]
                if bons != todos:
                    fora.append(chave)
                    if not bons:
                        continue
                    valor = GLib.Variant("as", bons)
            if valor is None:
                linhas.append(f"#@ {esquema} {chave}")
            elif _serve(chave, valor.unpack()):
                linhas.append(f"#@ {esquema} {chave} {valor.print_(False)}")
            else:
                fora.append(chave)
    return linhas


def interpretar(texto):
    """([(esquema, chave, Variant ou None para o padrão)], quantas linhas foram ignoradas)."""
    validos, ignorados = {}, 0
    gnome = disponivel()
    for linha in texto.splitlines():
        if not linha.startswith("#@"):
            continue
        partes = linha[2:].strip().split(maxsplit=2)
        ajustes = None
        if gnome and len(partes) >= 2 and partes[1] in PERMITIDOS.get(partes[0], ()):
            ajustes = _abrir(partes[0])
        if not ajustes or not ajustes.props.settings_schema.has_key(partes[1]):
            ignorados += 1
            continue
        esquema, chave = partes[:2]
        valor = None
        if len(partes) == 3:
            definicao = ajustes.props.settings_schema.get_key(chave)
            try:
                valor = GLib.Variant.parse(definicao.get_value_type(), partes[2], None, None)
            except GLib.Error:
                ignorados += 1
                continue
            # parse() devolve None, sem erro, para texto que não é Unicode válido, como '\ud800'.
            if valor is None or not definicao.range_check(valor) or not _serve(chave, valor.unpack()):
                ignorados += 1
                continue
        validos[esquema, chave] = valor
    return [(*onde, valor) for onde, valor in validos.items()], ignorados


def ler(caminho):
    return interpretar(ler_texto(caminho))


def aplicar(ajustes):
    """Grava os ajustes lidos por ler(). Devolve quantos o sistema aceitou."""
    aplicados = 0
    for esquema, chave, valor in ajustes:
        destino = _abrir(esquema)
        if not destino.is_writable(chave):
            continue
        if valor is None:
            destino.reset(chave)
        else:
            destino.set_value(chave, valor)
        aplicados += 1
    Gio.Settings.sync()  # a linha de comando pode terminar em seguida
    return aplicados


def atuais(chaves):
    """{(esquema, chave): valor agora}, para devolver depois de uma instalação."""
    return {(e, c): destino.get_user_value(c) for e, c in chaves if (destino := _abrir(e))}


def manter(texto, antes):
    """Depois de instalar: desfaz o que a instalação mudou nos ajustes restaurados (antes = atuais()) e
    aplica os do backup que só agora existem neste computador. Devolve as chaves aplicadas."""
    finais = [(e, c, antes.get((e, c), valor)) for e, c, valor in interpretar(texto)[0]]
    aplicar(finais)
    return [(e, c) for e, c, _ in finais]


def pasta_anteriores():
    return pasta_estado() / "ajustes-anteriores"


def guardar_anteriores(catalogo):
    """Salva os ajustes atuais num arquivo novo, que se restaura como qualquer backup.

    Ficam os mais recentes e o primeiro de todos, que é o estado original."""
    pasta = pasta_anteriores()
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"{datetime.now():%Y-%m-%d_%H-%M-%S_%f}.txt"
    arquivo.touch(mode=0o600, exist_ok=False)
    try:
        catalogo.salvar_lista(arquivo, [], exportar())  # mantém as permissões
    except OSError:
        arquivo.unlink()  # vazio, passaria por "o primeiro de todos"
        raise
    for antigo in sorted(pasta.glob("*.txt"))[1:1 - MAXIMO_ANTERIORES]:
        antigo.unlink()
    return arquivo
