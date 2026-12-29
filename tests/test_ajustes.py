"""Backup e restauração. Os ajustes vivem num backend em memória: nada no sistema muda."""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_linix  # também põe app/ no caminho

import catalogo  # noqa: E402
import main  # noqa: E402

try:
    import ajustes
    from gi.repository import Gio, GLib
except ImportError:
    ajustes = None

INTERFACE = "org.gnome.desktop.interface"
TOUCHPAD = "org.gnome.desktop.peripherals.touchpad"


class ComAjustes(unittest.TestCase):
    def setUp(self):
        fonte = ajustes and Gio.SettingsSchemaSource.get_default()
        if not fonte or not all(fonte.lookup(e, True) for e in (INTERFACE, TOUCHPAD)):
            self.skipTest("PyGObject ou os esquemas do GNOME não estão instalados")
        backend, abertos = Gio.memory_settings_backend_new(), {}

        def abrir(esquema):
            if esquema not in abertos and fonte.lookup(esquema, True):
                abertos[esquema] = Gio.Settings.new_with_backend(esquema, backend)
            return abertos.get(esquema)

        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        for troca in (mock.patch.object(ajustes, "_abrir", abrir),
                      mock.patch.dict(os.environ, XDG_CURRENT_DESKTOP="GNOME", XDG_STATE_HOME=pasta.name,
                                      HOME=pasta.name)):
            troca.start()
            self.addCleanup(troca.stop)
        self.interface, self.touchpad = abrir(INTERFACE), abrir(TOUCHPAD)
        self.c = test_linix.Catalogo()

    def arquivo(self, *linhas):
        caminho = self.pasta / "backup.txt"
        caminho.write_text("".join(f"{linha}\n" for linha in linhas), encoding="utf-8")
        return caminho

    def mudados(self):
        return [linha for linha in ajustes.exportar() if len(linha.split()) > 3]


class TestAjustes(ComAjustes):
    def test_ida_e_volta(self):
        self.interface.set_string("clock-format", "12h")
        self.interface.set_string("font-name", "Ubuntu Sans 11")
        self.interface.set_double("text-scaling-factor", 1.15)
        self.interface.set_int("cursor-size", 32)
        self.touchpad.set_string("send-events", "disabled-on-external-mouse")
        self.touchpad.set_double("speed", -0.3)
        vlc = self.c.achar("vlc")
        original = ajustes.exportar()
        caminho = self.pasta / "backup.txt"
        self.c.salvar_lista(caminho, [vlc], original)

        self.interface.set_string("clock-format", "24h")
        self.interface.set_boolean("enable-animations", False)  # no backup, está no padrão
        self.touchpad.reset("speed")
        lidos, ignorados = ajustes.ler(caminho)
        self.assertEqual((ajustes.aplicar(lidos), ignorados), (len(original), 0))
        self.assertEqual(ajustes.exportar(), original)
        self.assertIsNone(self.interface.get_user_value("enable-animations"))
        # Quem lê só os itens (inclusive versões antigas) vê os "#@" como comentários.
        self.assertEqual(self.c.ler_lista(caminho), ([vlc], []))

    def test_perfil_antigo_abre(self):
        perfil = test_linix.RAIZ / "perfis/essencial.txt"
        self.assertEqual(ajustes.ler(perfil), ([], 0))
        self.assertTrue(self.c.ler_lista(perfil)[0])

    def test_linha_ruim_nao_altera_nada(self):
        ruins = (
            "#@ org.gnome.desktop.screensaver lock-enabled false",     # fora da lista
            f"#@ {INTERFACE} toolkit-accessibility true",              # chave fora da lista
            f"#@ {INTERFACE} enable-animations 'não'",                 # tipo errado
            f"#@ {INTERFACE} cursor-size 5000",
            f"#@ {INTERFACE} text-scaling-factor 0.5",                 # o sistema aceita, mas não dá para usar
            f"#@ {INTERFACE} text-scaling-factor nan",
            f"#@ {TOUCHPAD} speed 7.0",                                # fora da faixa do esquema
            f"#@ {TOUCHPAD} speed nan",
            f"#@ {INTERFACE} clock-format 'x'",                        # fora das opções do esquema
            f"#@ {INTERFACE} gtk-theme '$(reboot)'",
            f"#@ {INTERFACE} gtk-theme '../../tmp/x'",
            f"#@ {INTERFACE} font-name '{'a' * 101}'",
            f"#@ {INTERFACE} icon-theme 'a\\nb'",
            f"#@ {INTERFACE} icon-theme 'a\0b'",
            f"#@ {TOUCHPAD} send-events 'disabled'",
            f"#@ {INTERFACE} gtk-theme '\\ud800'",                     # parse() devolve None, sem erro
            f"#@ {INTERFACE} gtk-theme '\\U00110000'",
            f"#@ {INTERFACE}",
            "#@",
        )
        for linha in ruins:
            with self.subTest(linha[:80]):
                self.assertEqual(ajustes.ler(self.arquivo(linha)), ([], 1))
        self.assertEqual(self.mudados(), [])

    def test_lista_de_textos(self):
        linha = "#@ org.gnome.shell favorite-apps "
        if not ajustes._abrir("org.gnome.shell"):
            self.skipTest("sem o esquema do GNOME Shell")
        self.assertEqual(ajustes.ler(self.arquivo(linha + "['firefox_firefox.desktop']"))[1], 0)
        for ruim in ("['ok', '$(x)']", "['ok', '\\ud800']", str(["a"] * (ajustes.MAXIMO_LISTA + 1))):
            self.assertEqual(ajustes.ler(self.arquivo(linha + ruim)), ([], 1))

    def test_touchpad_desligado_nao_e_exportado(self):
        self.touchpad.set_string("send-events", "disabled")
        self.assertNotIn("send-events", "\n".join(ajustes.exportar()))

    def test_arquivo_grande_e_recusado(self):
        caminho = self.arquivo(f"#@ {INTERFACE} clock-format '12h'", "#" * catalogo.MAXIMO_ARQUIVO)
        self.assertRaises(ValueError, ajustes.ler, caminho)
        self.assertEqual(self.aplicar(caminho), 2)
        self.assertEqual(self.mudados(), [])

    def test_sem_gnome_ficam_so_os_programas(self):
        with mock.patch.dict(os.environ, XDG_CURRENT_DESKTOP="KDE"):
            self.assertEqual(ajustes.exportar(), [])
            self.assertEqual(ajustes.ler(self.arquivo(f"#@ {INTERFACE} clock-format '12h'")), ([], 1))

    def test_ids_desconhecidos_saem_limpos(self):
        self.assertEqual(self.c.ler_lista(self.arquivo("\x1b]0;x\x07" + "a" * 200))[1], ["]0;x" + "a" * 76])

    # ---------- linha de comando ----------
    def aplicar(self, caminho, *opcoes, resposta="", instalar=lambda *_: 0):
        with mock.patch.object(main, "carregar", lambda: self.c), mock.patch.object(main, "executar", instalar), \
                mock.patch("builtins.input", lambda _: resposta), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main.main(["aplicar", *opcoes, str(caminho)])

    def test_guarda_os_anteriores_e_da_para_voltar(self):
        self.interface.set_string("clock-format", "24h")
        caminho = self.arquivo(f"#@ {INTERFACE} clock-format '12h'")

        def instalar(*_):
            self.interface.set_string("clock-format", "24h")  # como um item de tema faria
            return 0

        self.assertEqual(self.aplicar(caminho, "-s", instalar=instalar), 0)
        self.assertEqual(self.interface.get_string("clock-format"), "12h", "reaplica no fim da instalação")
        anteriores, = self.anteriores()
        self.assertEqual(anteriores.stat().st_mode & 0o777, 0o600)
        self.aplicar(anteriores, resposta="s")
        self.assertEqual(self.interface.get_string("clock-format"), "24h")

    def test_sem_confirmar_nada_muda(self):
        self.aplicar(self.arquivo(f"#@ {INTERFACE} clock-format '12h'"), resposta="n")
        self.assertEqual(self.mudados(), [])
        self.assertEqual(self.anteriores(), [])

    def anteriores(self):
        return sorted((self.pasta / "linix/ajustes-anteriores").glob("*.txt"))

    def test_cada_restauracao_guarda_um_arquivo_e_o_original_fica(self):
        self.interface.set_string("font-name", "Original 11")
        original = ajustes.guardar_anteriores(self.c)
        for n in range(ajustes.MAXIMO_ANTERIORES + 3):
            self.interface.set_string("font-name", f"Letra {n}")
            ultimo = ajustes.guardar_anteriores(self.c)
        guardados = self.anteriores()
        self.assertEqual(len(guardados), ajustes.MAXIMO_ANTERIORES)
        self.assertEqual((guardados[0], guardados[-1]), (original, ultimo))
        self.assertIn("'Original 11'", original.read_text())
        self.assertEqual({a.stat().st_mode & 0o777 for a in guardados}, {0o600})

    def test_falha_ao_guardar_nao_deixa_arquivo_vazio(self):
        with mock.patch.object(self.c, "salvar_lista", side_effect=OSError("disco cheio")):
            self.assertRaises(OSError, ajustes.guardar_anteriores, self.c)
        self.assertEqual(self.anteriores(), [])

    def test_arquivo_que_so_se_le_uma_vez(self):
        """Como em `linix aplicar <(...)`: programas e ajustes saem da mesma leitura."""
        leitura, escrita = os.pipe()
        self.addCleanup(os.close, leitura)
        os.write(escrita, f"multimidia/vlc\n#@ {INTERFACE} clock-format '12h'\n".encode())
        os.close(escrita)
        pedidos = []
        self.aplicar(f"/dev/fd/{leitura}", "-s", instalar=lambda _, itens, __: pedidos.append(itens) or 0)
        self.assertEqual(pedidos, [[self.c.achar("vlc")]])
        self.assertEqual(self.interface.get_string("clock-format"), "12h")

    def test_depois_de_instalar_so_volta_o_que_a_instalacao_mudou(self):
        texto = f"#@ {INTERFACE} clock-format '12h'\n#@ {INTERFACE} cursor-size 32\n"
        ajustes.aplicar(ajustes.interpretar(texto)[0])
        self.interface.set_int("cursor-size", 48)  # a pessoa mudou depois de restaurar
        antes = ajustes.atuais([(INTERFACE, "clock-format"), (INTERFACE, "cursor-size")])
        self.interface.set_string("clock-format", "24h")  # o item instalado mudou
        # A última chave não existia ao restaurar (extensão ainda por instalar): vale a do backup.
        aplicadas = ajustes.manter(texto + f"#@ {TOUCHPAD} speed 0.5\n", antes)
        self.assertEqual((self.interface.get_string("clock-format"), self.interface.get_int("cursor-size"),
                          self.touchpad.get_double("speed"), len(aplicadas)), ("12h", 48, 0.5, 3))

    def test_fonte_com_variacao(self):
        self.interface.set_string("font-name", "Ubuntu Sans 11 @wght=500")
        linhas = [linha for linha in ajustes.exportar() if "font-name" in linha and "@wght" in linha]
        self.assertEqual(ajustes.ler(self.arquivo(*linhas))[1], 0)
        self.assertEqual(len(linhas), 1)
        self.assertEqual(ajustes.ler(self.arquivo(f"#@ {INTERFACE} gtk-theme 'a@b'")), ([], 1))

    def test_avisa_o_que_ficou_fora_e_mantem_os_favoritos_bons(self):
        shell = ajustes._abrir("org.gnome.shell")
        if not shell:
            self.skipTest("sem o esquema do GNOME Shell")
        shell.set_strv("favorite-apps", ["firefox.desktop", "estranho (1).desktop"])
        self.touchpad.set_string("send-events", "disabled")
        fora = []
        linhas = ajustes.exportar(fora)
        self.assertEqual(sorted(fora), ["favorite-apps", "send-events"])
        self.assertIn("#@ org.gnome.shell favorite-apps ['firefox.desktop']", linhas)
        saida = io.StringIO()
        with mock.patch.object(main, "carregar", lambda: self.c), contextlib.redirect_stderr(saida), \
                contextlib.redirect_stdout(io.StringIO()):
            main.main(["exportar", str(self.pasta / "b.txt")])
        self.assertIn("favorite-apps", saida.getvalue())


class TestGravacao(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.alvo = self.pasta / "alvo.txt"
        self.alvo.write_text("antigo")
        self.alvo.chmod(0o640)
        self.link = self.pasta / "link.txt"
        self.link.symlink_to(self.alvo)

    def test_mantem_link_e_permissoes(self):
        catalogo.gravar_texto(self.link, "novo")
        self.assertTrue(self.link.is_symlink())
        self.assertEqual((self.alvo.read_text(), self.alvo.stat().st_mode & 0o777), ("novo", 0o640))

    def test_falha_nao_estraga_o_arquivo(self):
        with mock.patch.object(catalogo.os, "replace", side_effect=OSError):
            self.assertRaises(OSError, test_linix.Catalogo().salvar_lista, self.link, [])
        self.assertEqual(self.alvo.read_text(), "antigo")
        self.assertEqual(sorted(p.name for p in self.pasta.iterdir()), ["alvo.txt", "link.txt"])


if __name__ == "__main__":
    unittest.main()
