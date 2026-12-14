"""Rode com: python3 -m unittest discover tests

Nada é instalado: os testes trocam sudo e afins por versões falsas."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
from catalogo import CHAVES, Catalogo, ler_cabecalho, pendentes  # noqa: E402


class TestCatalogo(unittest.TestCase):
    def setUp(self):
        self.c = Catalogo()

    def test_cabecalhos(self):
        for item in self.c.itens.values():
            with self.subTest(item.id):
                self.assertLessEqual(item.meta.keys(), CHAVES)
                texto = (RAIZ / "scripts" / f"{item.id}.sh").read_text()
                declarativo = {"apt", "flatpak", "snap", "github"} & item.meta.keys()
                self.assertTrue(declarativo or "\ninstalar()" in texto, "sem forma de instalar")
                self.assertTrue(declarativo or item.acao or "verificar" in item.meta, "sem forma de detectar")

    def test_github_tem_repositorio_e_pacote(self):
        for item in self.c.itens.values():
            if "github" in item.meta:
                self.assertRegex(item.meta["github"], r"^[\w-]+/[\w-]+ [a-z][a-z0-9-]+$", item.id)

    def test_destaque_vem_primeiro(self):
        craft = next(c for c in self.c.categorias if c.id == "craft")
        self.assertEqual(craft.itens[0].id, "craft/atualizar")

    def test_todo_item_tem_icone(self):
        for item in self.c.itens.values():
            with self.subTest(item.id):
                self.assertTrue(item.icone_simbolico or item.icone_proprio, "rode dev/baixar-icones.py")

    def test_sintaxe_bash(self):
        for s in [*RAIZ.glob("scripts/*/*.sh"), *RAIZ.glob("lib/*.sh"), *RAIZ.glob("*.sh")]:
            with self.subTest(s.name):
                r = subprocess.run(["bash", "-n", str(s)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_perfis_so_citam_itens_existentes(self):
        for p in (RAIZ / "perfis").glob("*.txt"):
            self.assertEqual(self.c.ler_lista(p)[1], [], p.name)
            self.assertIn("nome", ler_cabecalho(p))

    def test_busca_ignora_acento(self):
        self.assertIn("multimidia/vlc", [i.id for i in self.c.buscar("VIDEO")])
        self.assertEqual([i.id for i in self.c.buscar("whatsapp")], ["internet/zapzap"])

    def test_pendentes(self):
        vlc, basico = self.c.achar("vlc"), self.c.achar("basico")
        vlc.instalado = basico.instalado = True
        self.assertEqual(pendentes([vlc], "instalar"), [])
        self.assertEqual(pendentes([vlc, basico], "remover"), [vlc])

    def test_perfil_ida_e_volta(self):
        itens = [self.c.achar("vlc"), self.c.achar("steam")]
        with tempfile.NamedTemporaryFile() as f:
            self.c.salvar_lista(f.name, itens)
            self.assertEqual(self.c.ler_lista(f.name), (itens, []))


class TestInterface(unittest.TestCase):
    def test_gtk_encontra_os_icones(self):
        try:
            import gui
        except (ImportError, ValueError):
            self.skipTest("GTK 3 e VTE não estão instalados")
        tema = gui.Gtk.IconTheme()
        for pasta in gui.PASTAS_ICONES:
            tema.append_search_path(str(pasta))
        for item in Catalogo().itens.values():
            if not item.icone_simbolico:
                with self.subTest(item.id):
                    nome = gui.nome_do_icone(item, tema)
                    self.assertIsNotNone(nome)
                    self.assertIsNotNone(tema.load_icon(nome, 44, 0))


class TestVersao(unittest.TestCase):
    def proxima(self, tag, *commits, arquivo="2.0.0"):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                "-c", "tag.gpgsign=false", *a], check=True, capture_output=True)
            Path(d, "dev").mkdir()
            Path(d, "VERSAO").write_text(arquivo + "\n")
            shutil.copy(RAIZ / "dev/proxima-versao.sh", Path(d, "dev"))
            git("init")
            git("commit", "--allow-empty", "-m", "feat: antigo")
            if tag:
                git("tag", tag)
            for c in commits:
                git("commit", "--allow-empty", "-m", c)
            return subprocess.run(["bash", f"{d}/dev/proxima-versao.sh"], capture_output=True, text=True,
                                  check=True).stdout.strip()

    def test_proxima_versao(self):
        self.assertEqual(self.proxima(None), "2.0.0")
        self.assertEqual(self.proxima("v2.0.0", "corrigir busca"), "2.0.1")
        self.assertEqual(self.proxima("v2.0.9", "x", "feat(gui): y"), "2.1.0")
        self.assertEqual(self.proxima("v2.3.1", "feat!: y"), "3.0.0")
        self.assertEqual(self.proxima("v2.3.1", "feat: y", arquivo="4.0.0"), "4.0.0")
        self.assertEqual(self.proxima("v2.10.0", "x", arquivo="2.9.0"), "2.10.1")


class TestFila(unittest.TestCase):
    def rodar(self, *args, falhar=""):
        with tempfile.TemporaryDirectory() as d:
            registro, progresso = Path(d, "log"), Path(d, "progresso")
            registro.touch()
            falso = Path(d, "sudo")
            falso.write_text('#!/bin/bash\necho "$*" >> "$REGISTRO"\n'
                             '[ -n "$FALHAR" ] && [[ "$*" == *"$FALHAR"* ]] && exit 1\nexit 0\n')
            falso.chmod(0o755)
            r = subprocess.run(["bash", str(RAIZ / "lib/fila.sh"), *args], capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=60,
                               env={**os.environ, "PATH": f"{d}:{os.environ['PATH']}", "REGISTRO": str(registro),
                                    "FALHAR": falhar, "LINIX_PROGRESSO": str(progresso)})
            return r, registro.read_text(), progresso.read_text().split("\n")[:-1] if progresso.exists() else []

    def test_instala_e_atualiza_lista_uma_vez(self):
        r, log, progresso = self.rodar("instalar", "multimidia/vlc", "utilitarios/gparted")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("install -y vlc", log)
        self.assertIn("install -y gparted", log)
        self.assertEqual(sum(l.endswith(" update") for l in log.splitlines()), 1)
        self.assertEqual(progresso[-1], "ok utilitarios/gparted")

    def test_continua_depois_de_falha(self):
        r, log, progresso = self.rodar("instalar", "multimidia/vlc", "utilitarios/gparted", falhar="install -y vlc")
        self.assertEqual(r.returncode, 1)
        self.assertEqual([p for p in progresso if not p.startswith("inicio")],
                         ["erro multimidia/vlc", "ok utilitarios/gparted"])

    def test_repositorio_fora_do_ar_nao_impede_instalacao(self):
        r, log, _ = self.rodar("instalar", "multimidia/vlc", falhar=" update")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("install -y vlc", log)

    def test_remocao_do_apt_pede_confirmacao(self):
        _, log, _ = self.rodar("remover", "multimidia/vlc")
        self.assertIn("remove vlc", log)
        self.assertNotIn("-y", log)

    def test_sem_sudo_nao_faz_nada(self):
        r, log, progresso = self.rodar("instalar", "multimidia/vlc", falhar="-v")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("install", log)
        self.assertEqual(progresso, [])


if __name__ == "__main__":
    unittest.main()
