"""Lê e troca a aparência do GNOME. Sem nada de interface, para poder ser testado."""
import os
import re
from pathlib import Path

from gi.repository import Gio

from catalogo import EXTENSOES
from idioma import t

INTERFACE = "org.gnome.desktop.interface"
SHELL = "org.gnome.shell.extensions.user-theme"

# cor do GNOME: (nome, hexadecimal, variante do Yaru mais próxima)
CORES = {
    "orange": (t("Laranja"), "#e95420", ""), "yellow": (t("Amarelo"), "#c88800", "yellow"),
    "green": (t("Verde"), "#3a944a", "olive"), "teal": (t("Verde-azulado"), "#2190a4", "prussiangreen"),
    "blue": (t("Azul"), "#3584e4", "blue"), "purple": (t("Roxo"), "#9141ac", "purple"),
    "pink": (t("Rosa"), "#d56199", "magenta"), "red": (t("Vermelho"), "#e62d42", "red"),
    "slate": (t("Cinza"), "#6f8396", "sage"), "brown": (t("Marrom"), "#8a6a4f", "wartybrown"),
}

# Existem só para completar outros temas.
ICONES_INTERNOS = {"hicolor", "locolor", "default", "LoginIcons", "ubuntu-mono-dark", "ubuntu-mono-light"}

# (nome, descrição, escuro, cor, janelas, ícones, cursor, item do catálogo que o instala)
CONJUNTOS = (
    ("Ubuntu claro", t("O visual original"), False, "orange", "Yaru", "Yaru", "Yaru", None),
    ("Ubuntu escuro", t("O original, em versão escura"), True, "orange", "Yaru", "Yaru", "Yaru", None),
    ("Roxo escuro", t("Yaru roxo com ícones Papirus"), True, "purple", "Yaru", "Papirus", "Yaru", "aparencia/papirus"),
    ("macOS claro", t("WhiteSur claro"), False, "blue", "WhiteSur", "WhiteSur", "WhiteSur-cursors", "aparencia/whitesur"),
    ("macOS escuro", t("WhiteSur escuro"), True, "blue", "WhiteSur", "WhiteSur", "WhiteSur-cursors", "aparencia/whitesur"),
    ("Colloid escuro", t("Cantos arredondados"), True, "blue", "Colloid", "Yaru", "Yaru", "aparencia/colloid"),
    ("Dracula", t("Escuro, com roxo e rosa"), True, "purple", "Dracula", "Yaru", "Yaru", "aparencia/dracula"),
    ("Nordic", t("Escuro, em azul gelado"), True, "blue", "Nordic", "Yaru", "Yaru", "aparencia/nordic"),
    ("Tokyo Night", t("Escuro, azul e violeta"), True, "purple", "Tokyonight", "Yaru", "Yaru", "aparencia/tokyonight"),
    ("Catppuccin", t("Escuro, em tons pastel"), True, "purple", "Catppuccin", "Yaru", "Yaru", "aparencia/catppuccin"),
    ("Gruvbox", t("Escuro, quente e retrô"), True, "yellow", "Gruvbox", "Yaru", "Yaru", "aparencia/gruvbox"),
    ("Everforest", t("Escuro, em verde suave"), True, "green", "Everforest", "Yaru", "Yaru", "aparencia/everforest"),
    ("Orchis claro", t("Inspirado no Material"), False, "blue", "Orchis", "Yaru", "Yaru", "aparencia/orchis"),
    ("Fluent claro", t("Estilo Windows 11"), False, "blue", "Fluent", "Yaru", "Yaru", "aparencia/fluent"),
    ("Graphite escuro", t("Tons de cinza"), True, "slate", "Graphite", "Yaru", "Yaru", "aparencia/graphite"),
    ("Arc claro", t("Clássico, com barra azulada"), False, "blue", "Arc", "Yaru", "Yaru", "aparencia/arc"),
)

# Só para mostrar: o nome original continua sendo a chave. Os demais são nomes próprios.
NOMES = {
    "Ubuntu claro": t("Ubuntu claro"),
    "Ubuntu escuro": t("Ubuntu escuro"),
    "Roxo escuro": t("Roxo escuro"),
    "macOS claro": t("macOS claro"),
    "macOS escuro": t("macOS escuro"),
    "Colloid escuro": t("Colloid escuro"),
    "Orchis claro": t("Orchis claro"),
    "Fluent claro": t("Fluent claro"),
    "Graphite escuro": t("Graphite escuro"),
    "Arc claro": t("Arc claro"),
}

# Fundo e destaque de cada conjunto na miniatura, tirados dos próprios temas.
MINIATURAS = {
    "Roxo escuro": ("#2c2c2c", "#7764d8"), "macOS claro": ("#f5f5f5", "#0860f2"), "macOS escuro": ("#333333", "#0860f2"),
    "Colloid escuro": ("#2c2c2c", "#3c84f7"), "Dracula": ("#282a36", "#bd93f9"), "Nordic": ("#2e3440", "#88c0d0"),
    "Tokyo Night": ("#1a1b26", "#7aa2f7"), "Catppuccin": ("#1e1e2e", "#cba6f7"), "Gruvbox": ("#282828", "#d79921"),
    "Everforest": ("#2d353b", "#a7c080"), "Orchis claro": ("#ffffff", "#1a73e8"), "Fluent claro": ("#f2f2f2", "#0078d4"),
    "Graphite escuro": ("#0f0f0f", "#e0e0e0"), "Arc claro": ("#f5f6f7", "#5294e2"),
}


def _pastas(tipo):
    casa = Path.home()
    dados = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    return [casa / f".{tipo}", casa / ".local/share" / tipo, *(Path(d) / tipo for d in dados.split(":"))]


def _listar(tipo, serve):
    achados = set()
    for pasta in _pastas(tipo):
        try:
            achados |= {tema.name for tema in pasta.iterdir() if serve(tema)}
        except OSError:
            continue
    return achados


def _tem_icones(tema):
    try:
        texto = (tema / "index.theme").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return bool(re.search(r"^Directories=.+", texto, re.M)) and "Hidden=true" not in texto


def temas_janelas():
    return _listar("themes", lambda tema: (tema / "gtk-3.0" / "gtk.css").exists()
                   and not tema.name.endswith("hdpi")) | {"Adwaita"}


def temas_icones():
    return _listar("icons", lambda tema: tema.name not in ICONES_INTERNOS and _tem_icones(tema))


def temas_cursor():
    return _listar("icons", lambda tema: (tema / "cursors").is_dir() and tema.name != "default")


def temas_shell():
    return _listar("themes", lambda tema: (tema / "gnome-shell" / "gnome-shell.css").exists())


MODO = re.compile(r"-(dark|light)(?=-|$)", re.I)


def familia(nome):
    """"Colloid-Dark" e "Colloid-Light" são "Colloid"; todas as cores do Yaru são "Yaru"."""
    return "Yaru" if nome.startswith("Yaru") else MODO.sub("", nome)


def familias(temas):
    return sorted({familia(tema) for tema in temas}, key=str.lower)


def variante(nome_familia, escuro, cor, temas):
    """Tema instalado da família que combina com o modo e a cor. None se não houver nenhum."""
    if nome_familia == "Yaru":
        sufixo = CORES[cor][2] if cor in CORES else ""
        for base in ([f"Yaru-{sufixo}"] if sufixo else []) + ["Yaru"]:
            for tema in (f"{base}-dark", base) if escuro else (base,):
                if tema in temas:
                    return tema

    def ordem(tema):
        achado = MODO.search(tema)
        modo = achado[1].lower() if achado else ""
        return (modo != ("dark" if escuro else "light"), modo != "", tema)
    return min((tema for tema in temas if familia(tema) == nome_familia), key=ordem, default=None)


def _ajustes_do_painel():
    """O ajuste vem com a extensão "Temas do painel", do sistema ou da pasta do usuário."""
    achado = _ajustes(SHELL)
    pasta = EXTENSOES / "user-theme@gnome-shell-extensions.gcampax.github.com" / "schemas"
    if achado or not (pasta / "gschemas.compiled").exists():
        return achado
    fonte = Gio.SettingsSchemaSource.new_from_directory(str(pasta), Gio.SettingsSchemaSource.get_default(), False)
    esquema = fonte.lookup(SHELL, False)
    return Gio.Settings.new_full(esquema, None, None) if esquema else None


def _ajustes(esquema):
    fonte = Gio.SettingsSchemaSource.get_default()
    return Gio.Settings.new(esquema) if fonte and fonte.lookup(esquema, True) else None


def disponivel():
    """Só o GNOME e derivados obedecem a estes ajustes."""
    ambiente = os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    return any(a in ambiente for a in ("GNOME", "UNITY", "BUDGIE")) and _ajustes(INTERFACE) is not None


class Aparencia:
    CHAVES = ("color-scheme", "accent-color", "gtk-theme", "icon-theme", "cursor-theme",
              "font-name", "monospace-font-name", "text-scaling-factor")

    def __init__(self):
        self.interface = _ajustes(INTERFACE)
        self.shell = None
        existentes = self.interface.props.settings_schema.list_keys()
        self.chaves = [c for c in self.CHAVES if c in existentes]
        self.recarregar_temas()
        self._inicial = {c: self.interface.get_user_value(c) for c in self.chaves}

    def recarregar_temas(self):
        self.janelas, self.icones, self.cursores = temas_janelas(), temas_icones(), temas_cursor()
        if not self.shell:  # a extensão pode ter sido instalada com a tela aberta
            self.shell = _ajustes_do_painel()
            self._inicial_shell = self.shell and self.shell.get_user_value("name")
        self.shells = temas_shell() if self.shell else set()

    @property
    def escuro(self):
        if "color-scheme" in self.chaves:
            return self.interface.get_string("color-scheme") == "prefer-dark"
        return self.interface.get_string("gtk-theme").lower().endswith("-dark")

    @property
    def cor(self):
        if "accent-color" in self.chaves:
            return self.interface.get_string("accent-color")
        achado = re.match(r"Yaru-(\w+)", self.interface.get_string("gtk-theme"))
        return next((c for c, v in CORES.items() if achado and v[2] == achado[1]), "orange")

    def cores(self):
        """Cores que este sistema aceita."""
        if "accent-color" in self.chaves:
            aceitas = self.interface.props.settings_schema.get_key("accent-color").get_range().unpack()[1]
            return [c for c in CORES if c in aceitas]
        return [c for c, v in CORES.items() if not v[2] or f"Yaru-{v[2]}" in self.janelas]

    def familia_de(self, chave):
        return familia(self.interface.get_string(chave))

    def aplicar(self, escuro=None, cor=None, janelas=None, icones=None, cursor=None):
        """Troca só o que foi passado e ajusta as variantes de janelas e ícones ao modo e à cor."""
        escuro = self.escuro if escuro is None else escuro
        cor = cor or self.cor
        tema = variante(janelas or self.familia_de("gtk-theme"), escuro, cor, self.janelas)
        tema_icones = variante(icones or self.familia_de("icon-theme"), escuro, cor, self.icones)
        if "color-scheme" in self.chaves:
            self.interface.set_string("color-scheme", "prefer-dark" if escuro else "default")
        if "accent-color" in self.chaves and cor in self.cores():
            self.interface.set_string("accent-color", cor)
        if tema:
            self.interface.set_string("gtk-theme", tema)
        if tema_icones:
            self.interface.set_string("icon-theme", tema_icones)
        if cursor and cursor in self.cursores:
            self.interface.set_string("cursor-theme", cursor)

    def falta(self, conjunto):
        """True se algum tema do conjunto não está instalado."""
        _, _, escuro, cor, janelas, icones, cursor, _ = conjunto
        return not (variante(janelas, escuro, cor, self.janelas) and variante(icones, escuro, cor, self.icones)
                    and cursor in self.cursores)

    def aplicar_conjunto(self, conjunto):
        _, _, escuro, cor, janelas, icones, cursor, _ = conjunto
        self.aplicar(escuro, cor, janelas, icones, cursor)

    def desfazer(self):
        """Volta ao que estava quando a tela foi aberta."""
        for chave, valor in self._inicial.items():
            if valor is None:
                self.interface.reset(chave)
            else:
                self.interface.set_value(chave, valor)
        if self.shell:
            if self._inicial_shell is None:
                self.shell.reset("name")
            else:
                self.shell.set_value("name", self._inicial_shell)

    def restaurar_padrao(self):
        for chave in self.chaves:
            self.interface.reset(chave)
        if self.shell:
            self.shell.reset("name")
