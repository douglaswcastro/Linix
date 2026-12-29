"""Abre a interface numa tela virtual, passa pelas páginas e guarda uma imagem de cada.

Uso: GSETTINGS_BACKEND=memory XDG_CURRENT_DESKTOP=GNOME xvfb-run python3 tests/tela.py PASTA
Com o backend "memory" os temas trocados aqui não mudam o sistema."""
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
if os.environ.get("GSETTINGS_BACKEND") != "memory":
    sys.exit("Use GSETTINGS_BACKEND=memory, para não mexer nos temas desta máquina.")

# Registros e ajustes anteriores vão para uma pasta descartável.
estado_temporario = tempfile.TemporaryDirectory()
os.environ["XDG_STATE_HOME"] = estado_temporario.name

import ajustes  # noqa: E402
import gui  # noqa: E402
from gi.repository import Gdk, Gtk  # noqa: E402
from temas import CONJUNTOS  # noqa: E402

PASTA = Path(sys.argv[1])
PASTA.mkdir(parents=True, exist_ok=True)
erros = []
sys.excepthook = lambda *e: (erros.append(e), traceback.print_exception(*e))


def esperar(condicao=lambda: False, limite=1.0, obrigatorio=False):
    fim = time.monotonic() + limite
    while time.monotonic() < fim and not condicao():
        while Gtk.events_pending():
            Gtk.main_iteration()
        time.sleep(0.01)
    if obrigatorio:
        assert condicao(), "demorou demais"


def foto(nome):
    esperar()
    w = janela.get_window()
    Gdk.pixbuf_get_from_window(w, 0, 0, w.get_width(), w.get_height()).savev(str(PASTA / f"{nome}.png"), "png", [], [])


def pagina():
    return janela.paginas.get_visible_child_name()


app = gui.Aplicativo()
app.register(None)
app.activate()
janela = app.get_active_window()
janela.resize(1160, 780)
esperar(lambda: janela.detectado, 60, True)
assert not janela.catalogo.achar("vlc").impedimento
foto("1-inicio")

janela.abrir_categoria(next(c for c in janela.catalogo.categorias if c.id == "multimidia"))
foto("2-categoria")

janela.abrir_categoria(next(c for c in janela.catalogo.categorias if c.id == "extensoes"))
foto("9-extensoes")

janela.abrir_idiomas()
foto("10-idiomas")
assert janela.visiveis and all(i.id.startswith("sistema/idioma-") for i in janela.visiveis)


def botoes(widget):
    if isinstance(widget, Gtk.Button) and widget.get_label():
        return [widget.get_label()]
    return [t for f in widget.get_children() for t in botoes(f)] if isinstance(widget, Gtk.Container) else []


def botoes_de_marcar(widget):
    if isinstance(widget, Gtk.CheckButton):
        return [widget]
    return [b for f in widget.get_children() for b in botoes_de_marcar(f)] if isinstance(widget, Gtk.Container) else []


# Item incompleto: estado forçado só na memória, para ver o cartão.
claude = janela.catalogo.achar("claude-code")
real = claude.instalado, claude.parcial
claude.instalado, claude.parcial = False, True
janela._preencher("Incompleto", "", [claude])
foto("11-incompleto")
assert sorted(botoes(janela.lista)) == ["Completar", "Remover"], botoes(janela.lista)
claude.instalado, claude.parcial = real

janela.busca.set_text("editor")
esperar(lambda: janela.buscando, 5, True)
foto("3-busca")
janela.busca.set_text("")
esperar(lambda: pagina() == "inicio", 5, True)

janela._mostrar_versao("99.0.0")
janela.abrir_temas()
foto("4-temas")
assert pagina() == "temas", "limpar a busca tirou da tela de temas"
t = janela.tela_temas.aparencia
t.aplicar_conjunto(CONJUNTOS[1])
foto("5-temas-escuro")
assert t.escuro
assert janela.tela_temas.escuro.get_active(), "a tela não acompanhou o sistema"
rolagem = janela.tela_temas.get_children()[0]
ajuste = rolagem.get_vadjustment()
ajuste.set_value(ajuste.get_upper())
foto("6-temas-fim")
t.desfazer()
foto("7-temas-desfeito")
assert not t.escuro
janela.revelador_versao.set_reveal_child(False)

# Backup e restauração, respondendo aos diálogos por código.
pasta = Path(estado_temporario.name)
backup = pasta / "backup.txt"
relogio = t.interface.get_string("clock-format")
t.interface.set_string("clock-format", "12h")
t.interface.set_int("cursor-size", 32)
gparted, vlc = janela.catalogo.achar("gparted"), janela.catalogo.achar("vlc")
janela.catalogo.salvar_lista(backup, [gparted], ajustes.exportar())
t.interface.set_string("clock-format", relogio)
perguntas, avisos = [], []
janela._perguntar = lambda titulo, *_: perguntas.append(titulo) or True
janela._avisar = lambda titulo, *_: avisos.append(titulo)

# Sem saber o que está instalado, não restaura; e um FIFO não trava a janela.
janela.detectado = False
janela.restaurar(backup)
janela.detectado = True
os.mkfifo(pasta / "fifo")
janela.restaurar(pasta / "fifo")
assert not perguntas and len(avisos) == 2 and t.interface.get_string("clock-format") == relogio, avisos

# Desmarcar o programa descarta a pendência.
janela.restaurar(backup)
assert janela.restauracao.ids == {gparted.id}
next(iter(botoes_de_marcar(janela.lista))).set_active(False)
assert janela.restauracao is None
janela.restaurar(backup)
janela._limpar_selecao()
assert janela.restauracao is None


def simular_instalacao(itens, resultado):
    """Sem rodar a fila: a instalação troca o relógio e termina com o resultado dado."""
    real = janela.terminal.spawn_async
    janela.terminal.spawn_async = lambda *_: None
    janela.executar("instalar", itens)
    janela.terminal.spawn_async = real
    Path(janela.progresso).write_text("".join(f"{resultado} {i.id}\n" for i in itens))
    t.interface.set_string("clock-format", "24h")
    janela._ao_terminar(None, 0 if resultado == "ok" else 256)
    esperar(lambda: janela.b_copiar.get_visible(), 10, True)


janela.restaurar(backup)
assert t.interface.get_string("clock-format") == "12h", (perguntas, avisos)
assert "ajuste" in perguntas[-1], perguntas
assert list((pasta / "linix/ajustes-anteriores").glob("*.txt"))
foto("12-restaurado")

# Instalar outra coisa não reaplica nada.
simular_instalacao([janela.catalogo.achar("steam")] if not janela.catalogo.achar("steam").instalado else
                   [next(i for i in janela.catalogo.itens.values() if i.acao)], "ok")
assert t.interface.get_string("clock-format") == "24h" and janela.restauracao

# Falhou: o que a instalação mudou volta, o que a pessoa mudou fica, e a pendência continua.
t.interface.set_string("clock-format", "12h")
t.interface.set_int("cursor-size", 48)
simular_instalacao([gparted], "erro")
assert t.interface.get_string("clock-format") == "12h" and t.interface.get_int("cursor-size") == 48
assert janela.restauracao and janela.b_concluir.get_visible()
janela._voltar_inicio()
del janela._perguntar, janela._avisar

# Uma instalação com o sudo falso do PATH: mostra o terminal e guarda o registro.
janela.executar("instalar", [janela.catalogo.achar("gparted")])
esperar(lambda: janela.b_copiar.get_visible(), 60, True)
foto("8-execucao")
assert "utilitarios/gparted" in janela.registro, janela.registro
assert t.interface.get_string("clock-format") == "12h" and janela.restauracao is None

sys.exit(bool(erros))
