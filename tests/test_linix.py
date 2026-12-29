"""Rode com: python3 -m unittest discover tests

Nada é instalado: os testes trocam sudo e afins por versões falsas."""
import os
import pty
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
import estado  # noqa: E402
from catalogo import CHAVES, Catalogo, contagem, ler_cabecalho, pendentes, tamanho_legivel  # noqa: E402


class TestCatalogo(unittest.TestCase):
    def setUp(self):
        self.c = Catalogo()

    def test_cabecalhos(self):
        for item in self.c.itens.values():
            with self.subTest(item.id):
                self.assertLessEqual(item.meta.keys(), CHAVES)
                texto = (RAIZ / "scripts" / f"{item.id}.sh").read_text()
                declarativo = {"apt", "flatpak", "snap", "github", "extensao"} & item.meta.keys()
                self.assertTrue(declarativo or "\ninstalar()" in texto, "sem forma de instalar")
                self.assertTrue(declarativo or item.acao or "verificar" in item.meta, "sem forma de detectar")

    def test_github_tem_repositorio_e_pacote(self):
        for item in self.c.itens.values():
            if "github" in item.meta:
                self.assertRegex(item.meta["github"], r"^[\w-]+/[\w-]+ [a-z][a-z0-9-]+$", item.id)

    def test_extensoes_tem_uuid_valido(self):
        uuids = [i.meta["extensao"] for i in self.c.itens.values() if "extensao" in i.meta]
        self.assertEqual(len(uuids), len(set(uuids)))
        for uuid in uuids:
            self.assertRegex(uuid, r"^[\w.-]+@[\w.-]+$")  # vira nome de pasta apagada na remoção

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

    def test_perfil_jogos_na_ordem(self):
        itens, desconhecidos = self.c.ler_lista(RAIZ / "perfis/jogos.txt")
        self.assertEqual(desconhecidos, [])
        self.assertEqual([i.id.split("/")[1] for i in itens], ["steam", "protonup", "heroic", "epic-games", "wine",
                                                              "mangohud", "gamemode", "discord", "ea-app"])
        for ident in ("jogos/epic-games", "jogos/ea-app"):
            self.assertGreater(self.c.itens[ident].tamanho, 0, ident)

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


class TestDisponibilidade(unittest.TestCase):
    def test_pendentes_pula_o_que_nao_serve(self):
        c = Catalogo()
        vlc, gimp = c.achar("vlc"), c.achar("gimp")
        c.aplicar_estado({"multimidia/gimp": True}, {vlc.id: "motivo", gimp.id: "motivo"})
        self.assertEqual(vlc.impedimento, "motivo")
        self.assertEqual(gimp.impedimento, "", "o que já está instalado continua podendo ser removido")
        self.assertEqual(pendentes([vlc, gimp], "instalar"), [])
        self.assertEqual(pendentes([vlc, gimp], "remover"), [gimp])

    def test_contagem_so_do_que_da_para_ter(self):
        c = Catalogo()
        vlc, gimp, obs = c.achar("vlc"), c.achar("gimp"), c.achar("obs")
        acao = next(i for i in c.itens.values() if i.acao)
        c.aplicar_estado({gimp.id: True}, {vlc.id: "motivo", gimp.id: "motivo"})
        self.assertEqual(contagem([vlc, gimp, obs, acao]), (1, 2))
        self.assertEqual(contagem([vlc, acao]), (0, 0))

    def test_requer_tem_explicacao(self):
        for item in Catalogo().itens.values():
            self.assertEqual("requer" in item.meta, "requer_aviso" in item.meta, item.id)

    def test_tamanhos_sao_de_itens_existentes(self):
        c = Catalogo()
        self.assertEqual(set(c.tamanhos) - set(c.itens), set())
        self.assertEqual((tamanho_legivel(250), tamanho_legivel(1536)), ("250 MB", "1,5 GB"))


class TestEstado(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        ambiente = mock.patch.dict(os.environ, XDG_STATE_HOME=pasta.name, XDG_CACHE_HOME=pasta.name)
        ambiente.start()
        self.addCleanup(ambiente.stop)

    def test_registro_esconde_a_pasta_pessoal(self):
        texto = estado.montar_registro("Tudo pronto", "instalar", ["jogos/steam"], f"erro em {Path.home()}/x")
        self.assertIn("erro em ~/x", texto)
        self.assertIn("jogos/steam", texto)
        arquivo = estado.salvar_registro(texto)
        self.assertEqual(arquivo.read_text(), texto)
        self.assertEqual(arquivo.stat().st_mode & 0o777, 0o600)

    def test_guarda_so_os_ultimos_registros(self):
        for n in range(40):
            (estado.pasta_registros() / f"2020-01-01_00-00-{n:02}.txt").touch()
        estado.salvar_registro("novo")
        restantes = sorted(estado.pasta_registros().iterdir())
        self.assertEqual(len(restantes), estado.MAXIMO_REGISTROS)
        self.assertEqual(restantes[-1].read_text(), "novo")

    def test_versao_nova(self):
        with mock.patch.object(estado, "RAIZ", self.pasta), \
                mock.patch.object(estado.urllib.request, "urlopen") as abrir:
            resposta = abrir.return_value.__enter__.return_value
            resposta.url = "https://github.com/douglaswcastro/Linix/releases/tag/v2.10.0"
            self.assertEqual(estado.versao_nova("2.9.1"), "2.10.0")
            self.assertIsNone(estado.versao_nova("2.10.0"))
            self.assertEqual(abrir.call_count, 2)  # consulta toda vez, sem guardar a resposta
            resposta.url = "https://github.com/login"
            self.assertIsNone(estado.versao_nova("2.9.1"))
            abrir.side_effect = OSError
            self.assertIsNone(estado.versao_nova("2.9.1"))


class TestTemas(unittest.TestCase):
    def setUp(self):
        try:
            import temas
        except ImportError:
            self.skipTest("PyGObject não está instalado")
        self.t = temas

    def test_familias(self):
        self.assertEqual(self.t.familias({"Yaru-purple-dark", "Yaru", "Colloid-Dark", "Colloid-Light", "Dracula"}),
                         ["Colloid", "Dracula", "Yaru"])

    def test_variante_segue_modo_e_cor(self):
        temas = {"Yaru", "Yaru-dark", "Yaru-purple", "Yaru-purple-dark", "Colloid-Dark", "Colloid-Light", "Dracula",
                 "Arc", "Arc-Dark", "Arc-Darker", "WhiteSur-Dark-solid", "adw-gtk3", "adw-gtk3-dark"}
        for familia, escuro, cor, esperado in (
                ("Yaru", False, "orange", "Yaru"), ("Yaru", True, "purple", "Yaru-purple-dark"),
                ("Yaru", True, "blue", "Yaru-dark"), ("Colloid", True, "blue", "Colloid-Dark"),
                ("Colloid", False, "blue", "Colloid-Light"), ("Dracula", False, "blue", "Dracula"),
                ("Arc", False, "blue", "Arc"), ("Arc", True, "blue", "Arc-Dark"),
                ("adw-gtk3", True, "blue", "adw-gtk3-dark"), ("adw-gtk3", False, "blue", "adw-gtk3"),
                ("Yaru", True, "teal", "Yaru-dark"), ("WhiteSur", True, "blue", None)):
            with self.subTest(familia=familia, escuro=escuro, cor=cor):
                self.assertEqual(self.t.variante(familia, escuro, cor, temas), esperado)

    def test_conjuntos_citam_itens_e_cores_que_existem(self):
        itens = Catalogo().itens
        self.assertLessEqual(self.t.MINIATURAS.keys(), {c[0] for c in self.t.CONJUNTOS})
        for conjunto in self.t.CONJUNTOS:
            self.assertIn(conjunto[3], self.t.CORES)
            self.assertTrue(conjunto[7] is None or conjunto[7] in itens, conjunto[7])


class TestOtimizacao(unittest.TestCase):
    """Com systemctl, gsettings, dpkg-query e sudo falsos."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.d = Path(pasta.name)
        falsos = {
            "sudo": 'echo "$*" >> "$REGISTRO"',
            "systemctl": '''case "$*" in *"is-enabled cups."*|*"--user is-enabled"*) echo enabled;;
              *"is-enabled bluetooth."*) echo disabled;; *is-active*) echo active;;
              *unmask*) echo "systemctl $*" >> "$REGISTRO";; *) exit 1;; esac''',
            "gsettings": '''case "$1" in get) echo "'antes $3'";; writable) ;;
              *) echo "gsettings $*" >> "$REGISTRO";; esac''',
            "dpkg-query": 'if [ -e "$REGISTRO.depois" ] || [ "${@: -1}" = preload ]; then echo installed; fi',
        }
        (self.d / "bin").mkdir()
        for nome, corpo in falsos.items():
            (self.d / "bin" / nome).write_text(f"#!/bin/bash\n{corpo}\n")
            (self.d / "bin" / nome).chmod(0o755)
        (self.d / "log").touch()

    def shell(self, comando):
        roteiro = f'set -eo pipefail; . "{RAIZ}/lib/linix.lib.sh"; . "{RAIZ}/lib/otimizacao.sh"; {comando}'
        r = subprocess.run(["bash", "-c", roteiro], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           env={**os.environ, "PATH": f"{self.d}/bin:{os.environ['PATH']}", "LINIX_RAIZ": str(RAIZ),
                                "LINIX_TMP": str(self.d), "REGISTRO": str(self.d / "log"), "LINIX_SIM": "1",
                                "XDG_STATE_HOME": str(self.d / "estado")})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout.split()

    def test_listas_saem_do_script(self):
        self.assertLessEqual({"cups", "bluetooth"}, set(self.shell("otim_servicos")))
        self.assertIn("zram-tools", self.shell("otim_pacotes"))
        self.assertIn("gtk-theme", self.shell("otim_ajustes"))
        self.assertTrue(self.shell("otim_servicos_usuario"))

    def test_todo_arquivo_alterado_e_restaurado(self):
        texto = (RAIZ / "otimizar-ubuntu-geral.sh").read_text()
        escritos = set(re.findall(r"(?:> ?|touch )(/etc/[\w./-]+)", texto))
        self.assertEqual(escritos, set(self.shell('printf "%s\\n" "${OTIM_ARQUIVOS[@]}"')))

    def test_salva_e_desfaz(self):
        self.shell("otim_salvar")
        self.assertEqual((self.d / "estado/linix/otimizacao/servicos").read_text().splitlines(),
                         ["cups enabled active", "bluetooth disabled active"]
                         if self.shell("otim_servicos").index("cups") < self.shell("otim_servicos").index("bluetooth")
                         else ["bluetooth disabled active", "cups enabled active"])
        (self.d / "log.depois").touch()  # a otimização instalou tudo
        self.shell("otim_desfazer")
        log = (self.d / "log").read_text()
        self.assertIn("systemctl enable cups.service", log)
        self.assertIn("systemctl start cups.service", log)
        self.assertNotIn("bluetooth", log, "já estava desligado antes")
        self.assertRegex(log, r"gsettings set \S+ gtk-theme 'antes gtk-theme'")
        self.assertIn("zram-tools", log)
        self.assertNotIn("preload", log, "já estava instalado antes")
        self.assertFalse((self.d / "estado/linix/otimizacao").exists())

    def test_desfaz_sem_registro(self):
        self.shell("otim_desfazer")
        log = (self.d / "log").read_text()
        self.assertIn("systemctl preset bluetooth.service", log)
        self.assertRegex(log, r"gsettings reset \S+ gtk-theme")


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


def criar_falsos(pasta, falsos):
    pasta.mkdir()
    for nome, corpo in falsos.items():
        (pasta / nome).write_text(f"#!/bin/bash\n{corpo}\n")
        (pasta / nome).chmod(0o755)


ASSINANTE_ANTIGO = "/C=US/L=Redwood City/O=Electronic Arts, Inc./OU=EAC/CN=Electronic Arts, Inc."
ASSINANTE_NOVO = r"CN=Electronic Arts\, Inc.,OU=EAC,O=Electronic Arts\, Inc.,L=Redwood City,C=US"


class ComFalsos(unittest.TestCase):
    """HOME temporário e comandos falsos: nada é instalado nem baixado."""

    FALSOS = {
        "sudo": 'echo "$*" >> "$REGISTRO"',
        "curl": 'while [ "$1" != -o ]; do shift; done; cp "${BAIXADO:-/dev/null}" "$2"',
    }

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.d = Path(pasta.name)
        self.casa = self.d / "casa"
        self.casa.mkdir()
        (self.d / "tmp").mkdir()
        (self.d / "log").touch()
        criar_falsos(self.d / "bin", self.FALSOS)
        self.env = {**os.environ, "PATH": f"{self.d}/bin:{os.environ['PATH']}", "HOME": str(self.casa),
                    "LINIX_RAIZ": str(RAIZ), "LINIX_TMP": str(self.d / "tmp"), "REGISTRO": str(self.d / "log"),
                    "LINIX_SIM": "1", "DISPLAY": ":99"}

    def item(self, acao, item, stdin=subprocess.DEVNULL, **env):
        return subprocess.run(["bash", str(RAIZ / "lib/item.sh"), acao, str(RAIZ / f"scripts/{item}.sh")],
                              capture_output=True, text=True, stdin=stdin, timeout=60, env={**self.env, **env})

    def log(self):
        return (self.d / "log").read_text()


class TestEpic(ComFalsos):
    def pacote(self, nome, arquitetura="amd64"):
        raiz = self.d / nome
        (raiz / "DEBIAN").mkdir(parents=True)
        (raiz / "DEBIAN/control").write_text(f"Package: {nome}\nVersion: 1\nArchitecture: {arquitetura}\n"
                                             "Maintainer: t <t@t>\nDescription: t\n")
        subprocess.run(["dpkg-deb", "--build", str(raiz), f"{raiz}.deb"], check=True, capture_output=True)
        return f"{raiz}.deb"

    def test_instala_o_pacote_certo(self):
        r = self.item("instalar", "jogos/epic-games", BAIXADO=self.pacote("epic-games-launcher"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"install -y {self.d}/tmp/epic-games.deb", self.log())

    def test_pacote_de_outra_arquitetura_nao_chega_no_apt(self):
        r = self.item("instalar", "jogos/epic-games", BAIXADO=self.pacote("epic-games-launcher", "arm64"))
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.log(), "")

    def test_pacote_com_outro_nome_nao_chega_no_apt(self):
        r = self.item("instalar", "jogos/epic-games", BAIXADO=self.pacote("outra-coisa"))
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.log(), "")


class TestEaApp(ComFalsos):
    FALSOS = {
        **ComFalsos.FALSOS,
        "dpkg": "echo amd64",
        "notify-send": 'echo "notify-send $*" >> "$REGISTRO"',
        "osslsigncode": """printf "Signer's certificate:\\n\\tSigner #0:\\n\\t\\tSubject: %s\\n" "$ASSINANTE"
            exit "${ASSINATURA:-0}"
            """,
        # Faz o papel do instalador: cria o EA app no prefixo recebido.
        "flatpak": """[ "$1" != info ] || exit "${SEM_BOTTLES:-0}"
            [ "$1" = run ] || exit 0
            echo "flatpak $*" >> "$REGISTRO"
            for a; do case $a in --env=WINEPREFIX=*) p=${a#*WINEPREFIX=} ;; esac; done
            case "$*" in *EAX_LAUNCH_CLIENT=0) ;; *) exit 0 ;; esac
            d="$p/drive_c/Program Files/Electronic Arts/EA Desktop/EA Desktop"
            mkdir -p "$d"; touch "$d/EALauncher.exe"
            if [ -n "${DEMORAR:-}" ]; then sleep "$DEMORAR"; fi
            exit "${CODIGO:-0}"
            """,
    }

    def setUp(self):
        super().setUp()
        self.env["ASSINANTE"] = ASSINANTE_NOVO
        self.prefixo = self.casa / "Games/umu/linix-ea-app"
        self.atalho = self.casa / ".local/share/applications/linix-ea-app.desktop"
        self.abrir = self.casa / ".local/share/linix/ea-app"

    def instalar(self, **env):
        return self.item("instalar", "jogos/ea-app", **env)

    def sobras(self):
        return list(self.casa.glob("Games/umu/*.exe"))

    def test_sucesso_cria_atalho_e_wrapper(self):
        for assinante, codigo in ((ASSINANTE_NOVO, "0"), (ASSINANTE_ANTIGO, "3")):
            with self.subTest(codigo=codigo):
                r = self.instalar(ASSINANTE=assinante, CODIGO=codigo)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(f'Exec="{self.abrir}"', self.atalho.read_text())
                self.assertTrue(os.access(self.abrir, os.X_OK))
                self.assertEqual(self.sobras(), [])
        verificar = Catalogo().itens["jogos/ea-app"].meta["verificar"]
        self.assertEqual(subprocess.run(["bash", "-c", verificar], env=self.env).returncode, 0)

    def test_sem_o_bottles_continua_instalado_e_removivel(self):
        self.assertEqual(self.instalar().returncode, 0)
        catalogo = Catalogo()
        ea = catalogo.itens["jogos/ea-app"]
        with mock.patch.dict(os.environ, {**self.env, "SEM_BOTTLES": "1"}):
            instalado = subprocess.run(["bash", "-c", ea.meta["verificar"]]).returncode == 0
        catalogo.aplicar_estado({ea.id: instalado})
        self.assertEqual(pendentes([ea], "remover"), [ea])
        r = self.item("remover", "jogos/ea-app", SEM_BOTTLES="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.atalho.exists())
        self.assertTrue(self.prefixo.is_dir())
        self.assertIn(f'rm -rf "{self.prefixo}"', r.stdout)

    def test_wrapper_diz_o_que_fazer(self):
        self.assertEqual(self.instalar().returncode, 0)
        for env, orientacao in (({"SEM_BOTTLES": "1"}, "Instale o Bottles pelo Linix"),
                                ({}, "Remova o EA app pelo Linix e instale de novo")):
            with self.subTest(orientacao):
                if not env:
                    next(self.prefixo.rglob("EALauncher.exe")).unlink()
                (self.d / "log").write_text("")
                r = subprocess.run([str(self.abrir)], env={**self.env, **env}, capture_output=True, text=True)
                self.assertEqual(r.returncode, 1)
                self.assertIn(orientacao, r.stderr)
                self.assertIn(orientacao, self.log())
                self.assertNotIn("flatpak run", self.log())

    def test_demora_demais_tem_mensagem_propria(self):
        r = self.instalar(CODIGO="124")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("demorou demais (limite de 30 minutos)", r.stderr)
        self.assertFalse(self.prefixo.exists())

    def test_variaveis_do_ambiente_nao_mandam_no_trap(self):
        alheio = self.d / "alheio"
        alheio.touch()
        self.prefixo.mkdir(parents=True)
        self.assertNotEqual(self.instalar(CODIGO="1", EA_PREFIXO_NOVO="1", EA_EXE=str(alheio)).returncode, 0)
        self.assertTrue(alheio.exists())
        self.assertTrue(self.prefixo.is_dir())

    def test_assinatura_errada_nao_executa(self):
        for env in ({"ASSINATURA": "1"}, {"ASSINANTE": "/C=US/O=Outra Empresa/CN=Electronic Arts, Inc."},
                    {"ASSINANTE": r"CN=x\,O=Electronic Arts\, Inc.\,y,O=Outra,C=US"}):
            with self.subTest(env):
                self.assertNotEqual(self.instalar(**env).returncode, 0)
                self.assertNotIn("flatpak run", self.log())
                self.assertFalse(self.prefixo.exists())

    def test_sem_tela_falha_cedo(self):
        self.assertNotEqual(self.instalar(DISPLAY="").returncode, 0)
        self.assertEqual(self.log(), "")

    def test_falha_apaga_so_o_prefixo_novo(self):
        self.assertNotEqual(self.instalar(CODIGO="1").returncode, 0)
        self.assertFalse(self.prefixo.exists())
        self.assertFalse(self.atalho.exists())
        self.assertEqual(self.sobras(), [])
        (self.prefixo / "jogo").mkdir(parents=True)
        self.assertNotEqual(self.instalar(CODIGO="1").returncode, 0)
        self.assertTrue((self.prefixo / "jogo").is_dir())
        self.assertFalse(self.atalho.exists())

    def test_cancelamento_apaga_o_prefixo_novo(self):
        for sinal in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(sinal.name):
                processo = subprocess.Popen(
                    ["bash", str(RAIZ / "lib/item.sh"), "instalar", str(RAIZ / "scripts/jogos/ea-app.sh")],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                    env={**self.env, "DEMORAR": "30"})
                limite = time.monotonic() + 20
                while not list(self.prefixo.glob("drive_c/*/*/*/*/EALauncher.exe")):
                    self.assertLess(time.monotonic(), limite)
                    time.sleep(0.05)
                os.killpg(processo.pid, sinal)  # como o Ctrl+C do terminal, que alcança o grupo todo
                self.assertNotEqual(processo.wait(timeout=20), 0)
                self.assertFalse(self.prefixo.exists())
                self.assertFalse(self.atalho.exists())
                self.assertEqual(self.sobras(), [])

    def remover(self, resposta=None, **env):
        """Instala e remove; com resposta, ela é digitada num terminal de verdade."""
        self.assertEqual(self.instalar().returncode, 0)
        if resposta is None:
            r = self.item("remover", "jogos/ea-app", **env)
        else:
            mestre, escravo = pty.openpty()
            try:
                os.write(mestre, f"{resposta}\n".encode())
                r = self.item("remover", "jogos/ea-app", stdin=escravo, **env)
            finally:
                os.close(mestre)
                os.close(escravo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.atalho.exists() or self.abrir.exists())
        return self.prefixo.exists()

    def test_remover_preserva_os_jogos_sem_resposta_explicita(self):
        self.assertTrue(self.remover(LINIX_SIM="1"))
        self.assertTrue(self.remover("s", LINIX_SIM="1"))
        self.assertTrue(self.remover(LINIX_SIM="0"))  # sem terminal
        (self.d / "resposta").write_text("s\n")
        with open(self.d / "resposta") as arquivo:  # entrada que não é um terminal
            self.assertEqual(self.item("remover", "jogos/ea-app", stdin=arquivo, LINIX_SIM="0").returncode, 0)
        self.assertTrue(self.prefixo.exists())
        self.assertTrue(self.remover("n", LINIX_SIM="0"))
        self.assertTrue(self.remover("", LINIX_SIM="0"))

    def test_remover_apaga_so_o_prefixo_quando_pedem(self):
        vizinho = self.casa / "Games/umu/outro-jogo"
        vizinho.mkdir(parents=True)
        self.assertFalse(self.remover("s", LINIX_SIM="0"))
        self.assertTrue(vizinho.is_dir())

    def test_wrapper_escolhe_a_maior_versao(self):
        self.assertEqual(self.instalar().returncode, 0)
        programa = self.prefixo / "drive_c/Program Files/Electronic Arts/EA Desktop"
        for versao in ("13.9.0", "13.100.0", "13.20.0"):
            (programa / versao / "EA Desktop").mkdir(parents=True)
            (programa / versao / "EA Desktop/EALauncher.exe").touch()
        subprocess.run([str(self.abrir)], env=self.env, check=True)
        self.assertIn("/13.100.0/EA Desktop/EALauncher.exe", self.log().splitlines()[-1])

    def test_falha_na_fila_nao_impede_o_proximo(self):
        r = subprocess.run(["bash", str(RAIZ / "lib/fila.sh"), "instalar", "jogos/ea-app", "multimidia/vlc"],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60,
                           env={**self.env, "CODIGO": "1"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("install -y vlc", self.log())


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
