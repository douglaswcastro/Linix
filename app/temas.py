"""Lê e troca a aparência do GNOME. Sem nada de interface, para poder ser testado."""
import os
import re
from pathlib import Path

from gi.repository import Gio

INTERFACE = "org.gnome.desktop.interface"
SHELL = "org.gnome.shell.extensions.user-theme"

# cor do GNOME: (nome, hexadecimal, variante do Yaru mais próxima)
CORES = {
    "orange": ("Laranja", "#e95420", ""), "yellow": ("Amarelo", "#c88800", "yellow"),
    "green": ("Verde", "#3a944a", "olive"), "teal": ("Verde-azulado", "#2190a4", "prussiangreen"),
    "blue": ("Azul", "#3584e4", "blue"), "purple": ("Roxo", "#9141ac", "purple"),
    "pink": ("Rosa", "#d56199", "magenta"), "red": ("Vermelho", "#e62d42", "red"),
    "slate": ("Cinza", "#6f8396", "sage"), "brown": ("Marrom", "#8a6a4f", "wartybrown"),
}

# (nome, descrição, escuro, cor, janelas, ícones, cursor, item do catálogo que o instala)
CONJUNTOS = (
    ("Ubuntu claro", "O visual original", False, "orange", "Yaru", "Yaru", "Yaru", None),
    ("Ubuntu escuro", "O original, em versão escura", True, "orange", "Yaru", "Yaru", "Yaru", None),
    ("Roxo escuro", "Yaru roxo com ícones Papirus", True, "purple", "Yaru", "Papirus", "Yaru", "aparencia/papirus"),
    ("macOS claro", "WhiteSur claro", False, "blue", "WhiteSur", "WhiteSur", "WhiteSur-cursors", "aparencia/whitesur"),
    ("macOS escuro", "WhiteSur escuro", True, "blue", "WhiteSur", "WhiteSur", "WhiteSur-cursors", "aparencia/whitesur"),
    ("Colloid escuro", "Cantos arredondados", True, "blue", "Colloid", "Yaru", "Yaru", "aparencia/colloid"),
    ("Dracula", "Escuro, com roxo e rosa", True, "purple", "Dracula", "Yaru", "Yaru", "aparencia/dracula"),
)


def _pastas(tipo):
    casa = Path.home()
    dados = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    return [casa / f".{tipo}", casa / ".local/share" / tipo, *(Path(d) / tipo for d in dados.split(":"))]


def _listar(tipo, serve):
    achados = set()
    for pasta in _pastas(tipo):
        try:
            achados |= {t.name for t in pasta.iterdir() if serve(t)}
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
    return _listar("themes", lambda t: (t / "gtk-3.0" / "gtk.css").exists()) | {"Adwaita"}


def temas_icones():
    return _listar("icons", lambda t: t.name not in ("hicolor", "locolor", "default") and _tem_icones(t))


def temas_cursor():
    return _listar("icons", lambda t: (t / "cursors").is_dir() and t.name != "default")


def temas_shell():
    return _listar("themes", lambda t: (t / "gnome-shell" / "gnome-shell.css").exists())


def familia(nome):
    """"Colloid-Dark" e "Colloid-Light" são "Colloid"; todas as cores do Yaru são "Yaru"."""
    return "Yaru" if nome.startswith("Yaru") else re.sub(r"-(dark|light)$", "", nome, flags=re.I)


def familias(temas):
    return sorted({familia(t) for t in temas}, key=str.lower)


def variante(nome_familia, escuro, cor, temas):
    """Tema instalado da família que combina com o modo e a cor. None se não houver nenhum."""
    bases = [nome_familia]
    if nome_familia == "Yaru" and CORES.get(cor, ("", "", ""))[2]:
        bases.insert(0, f"Yaru-{CORES[cor][2]}")
    finais = ("-dark", "-Dark", "") if escuro else ("-light", "-Light", "")
    for base in bases:
        for final in finais:
            if base + final in temas:
                return base + final
    return next((t for t in sorted(temas) if familia(t) == nome_familia), None)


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
        self.shell = _ajustes(SHELL)
        existentes = self.interface.props.settings_schema.list_keys()
        self.chaves = [c for c in self.CHAVES if c in existentes]
        self.recarregar_temas()
        self._inicial = {c: self.interface.get_user_value(c) for c in self.chaves}
        self._inicial_shell = self.shell and self.shell.get_user_value("name")

    def recarregar_temas(self):
        self.janelas, self.icones, self.cursores = temas_janelas(), temas_icones(), temas_cursor()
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
