"""Peças de interface usadas por mais de uma tela."""
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Pango  # noqa: E402


def rotulo(texto, classe=None, quebra=False, esmaecido=False):
    r = Gtk.Label(label=texto, xalign=0)
    if classe:
        r.get_style_context().add_class(classe)
    if esmaecido:
        r.get_style_context().add_class("dim-label")
    if quebra:
        r.set_line_wrap(True)
        r.set_lines(2)
        r.set_ellipsize(Pango.EllipsizeMode.END)
        r.set_max_width_chars(30)
    return r


def emblema(categoria, letra=None, lado=44, icone=None):
    """Quadrado colorido com o ícone da categoria ou a inicial do item."""
    caixa = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    caixa.set_size_request(lado, lado)
    caixa.get_style_context().add_class("emblema")
    css = Gtk.CssProvider()
    css.load_from_data(f"* {{ background-color: {categoria.cor}; border-radius: {lado // 4}px; }}".encode())
    caixa.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    if letra:
        filho = Gtk.Label(label=letra)
    else:
        filho = Gtk.Image.new_from_icon_name(icone or categoria.icone, Gtk.IconSize.BUTTON)
        filho.set_pixel_size(lado // 2)
    caixa.set_center_widget(filho)
    return caixa


def rolavel(filho):
    rolagem = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
    rolagem.add(filho)
    return rolagem


def grade(colunas):
    return Gtk.FlowBox(homogeneous=True, selection_mode=Gtk.SelectionMode.NONE,
                       min_children_per_line=1, max_children_per_line=colunas,
                       row_spacing=12, column_spacing=12, valign=Gtk.Align.START)
