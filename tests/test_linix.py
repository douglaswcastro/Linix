"""Rode com: python3 -m unittest discover tests

Nada é instalado: os testes trocam sudo e afins por versões falsas."""
import hashlib
import os
import pty
import re
import signal
import shutil
import ssl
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
                                                              "mangohud", "gamemode", "discord",
                                                              "ubisoft-connect", "ea-app", "battlenet"])
        for ident in ("jogos/epic-games", "jogos/ubisoft-connect", "jogos/ea-app", "jogos/battlenet"):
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


def assinante_antigo(empresa):
    return f"/C=US/L=Redwood City/O={empresa}/OU=EAC/CN={empresa}"


def assinante_novo(empresa):
    escapada = empresa.replace(",", "\\,")
    return f"CN={escapada},OU=EAC,O={escapada},L=Redwood City,C=US"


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


class TestClaude(ComFalsos):
    """O comando e o aplicativo são instalados juntos, e o comando funciona no shell da pessoa."""

    ITEM = "desenvolvimento/claude-code"
    FALSOS = {
        **ComFalsos.FALSOS,
        "apt-cache": '[ -z "$COM_REPO" ] || echo "  Candidate: 1.0"',
        "dpkg-query": '[ -z "$COM_APP" ] || printf installed',
    }

    def setUp(self):
        super().setUp()
        self.env.update(PATH=f"{self.d}/bin:/usr/bin:/bin", SHELL="/usr/bin/zsh")
        self.instalador = self.d / "instalador.sh"
        self.instalador.write_text('mkdir -p "$HOME/.local/bin"\n'
                                   'printf "#!/bin/sh\\necho oi\\n" > "$HOME/.local/bin/claude"\n'
                                   'chmod +x "$HOME/.local/bin/claude"\n')
        self.claude = self.casa / ".local/bin/claude"

    def instalado(self, **env):
        teste = Catalogo().itens[self.ITEM].meta["verificar"]
        return subprocess.run(["bash", "-c", f'. "{RAIZ}/lib/linix.lib.sh"\n{teste}'], env={**self.env, **env},
                              capture_output=True).returncode == 0

    def test_instala_o_comando_e_o_aplicativo(self):
        (self.casa / ".bashrc").write_text("# meu")
        r = self.item("instalar", self.ITEM, BAIXADO=str(self.instalador), COM_REPO="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.claude.exists())
        self.assertIn("install -y claude-desktop", self.log())
        self.assertNotIn("sources.list.d", self.log())  # já cadastrado: não cadastra de novo
        for rc in (".bashrc", ".zshrc"):
            with self.subTest(rc):
                r = subprocess.run(["bash", "-c", f'. "$HOME/{rc}"; . "$HOME/{rc}"; claude; echo "$PATH"'],
                                   env=self.env, capture_output=True, text=True)
                self.assertEqual(r.stdout, f"oi\n{self.claude.parent}:{self.env['PATH']}\n")

    def test_cadastra_o_repositorio_que_falta(self):
        r = self.item("instalar", self.ITEM, BAIXADO=str(self.instalador))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("tee /etc/apt/sources.list.d/claude-desktop.list", self.log())

    def test_completa_quem_so_tem_o_comando(self):
        subprocess.run(["bash", str(self.instalador)], env=self.env, check=True)
        self.assertFalse(self.instalado())
        for _ in range(2):
            r = self.item("instalar", self.ITEM, COM_REPO="1")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("install.sh", r.stdout)
        self.assertEqual((self.casa / ".zshrc").read_text().count("# Linix:"), 1)
        self.assertTrue(self.instalado(COM_APP="1"))

    def test_so_o_aplicativo_nao_conta_como_instalado(self):
        self.assertFalse(self.instalado(COM_APP="1"))

    def test_zsh_instalado_depois_mantem_o_comando_e_o_oh_my_zsh(self):
        omz = self.casa / ".oh-my-zsh"
        for p in ("templates", "custom/plugins/zsh-autosuggestions", "custom/plugins/zsh-syntax-highlighting"):
            (omz / p).mkdir(parents=True)
        (omz / "templates/zshrc.zsh-template").write_text("plugins=(git)\nsource $ZSH/oh-my-zsh.sh\n")
        criar_falsos(self.d / "bin2", {"zsh": ""})
        env = {"PATH": f"{self.d}/bin2:{self.env['PATH']}", "USER": "teste"}
        zshrc = self.casa / ".zshrc"
        self.item("instalar", self.ITEM, BAIXADO=str(self.instalador), COM_REPO="1")
        for _ in range(2):
            r = self.item("instalar", "desenvolvimento/zsh", **env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("oh-my-zsh.sh", zshrc.read_text())
            self.assertEqual(zshrc.read_text().count("# Linix:"), 1)
        zshrc.write_text("alias meu=ls\n")  # um .zshrc da pessoa nunca é trocado
        self.item("instalar", "desenvolvimento/zsh", **env)
        self.assertIn("alias meu=ls", zshrc.read_text())

    def test_remove_os_dois(self):
        subprocess.run(["bash", str(self.instalador)], env=self.env, check=True)
        r = self.item("remover", self.ITEM, COM_APP="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("remove -y claude-desktop", self.log())
        self.assertIn("rm -f /etc/apt/sources.list.d/claude-desktop.list", self.log())
        self.assertFalse(self.claude.exists())


class LojaComProton:
    """Cenários que valem para as três lojas de Windows. As classes abaixo dizem qual é a loja."""

    FALSOS = {
        **ComFalsos.FALSOS,
        "dpkg": "echo amd64",
        "notify-send": 'echo "notify-send $*" >> "$REGISTRO"',
        "osslsigncode": """echo "osslsigncode $*" >> "$REGISTRO"
            printf "Signer's certificate:\\n\\tSigner #0:\\n\\t\\tSubject: %s\\n" "$ASSINANTE"
            if [ -n "${FORJADO:-}" ]; then
              printf "\\tText description: x\\nSigner's certificate:\\n\\t\\tSubject: %s\\n" "$FORJADO"
            fi
            exit "${ASSINATURA:-0}"
            """,
        # Faz o papel do instalador: cria o programa no prefixo recebido. Com CLIENTE, também abre um
        # processo fora da própria árvore, como o flatpak-portal faz.
        "flatpak": """[ "$1" != info ] || exit "${SEM_BOTTLES:-0}"
            [ "$1" = run ] || exit 0
            echo "flatpak $*" >> "$REGISTRO"
            for a; do case $a in --env=WINEPREFIX=*) p=${a#*WINEPREFIX=} ;; esac; done
            case "$*" in *-instalador.*.exe*) ;; *) exit 0 ;; esac
            mkdir -p "$p/drive_c"
            if [ -z "${SEM_PROGRAMA:-}" ]; then
              IFS=: read -ra arquivos <<< "$CRIAR"
              for a in "${arquivos[@]}"; do mkdir -p "$(dirname "$p/$a")"; touch "$p/$a"; done
            fi
            if [ -n "${CLIENTE:-}" ]; then
              WINEPREFIX="$p/pfx/" setsid "$CLIENTE" >/dev/null 2>&1 </dev/null &
            fi
            if [ -n "${DEMORAR:-}" ]; then
              # Como o bwrap, leva junto o que está dentro dele (o "&" nasce ignorando o Ctrl+C).
              trap 'kill $s 2>/dev/null; exit 143' HUP INT TERM
              sleep "$DEMORAR" >/dev/null 2>&1 & s=$!
              wait $s
            fi
            exit "${CODIGO:-0}"
            """,
    }

    def setUp(self):
        super().setUp()
        self.env.update(ASSINANTE=assinante_novo(self.EMPRESA), CRIAR=":".join(self.ARQUIVOS),
                        LINIX_BNET_ESPERA="0.2", LINIX_BNET_INTERVALO="0.1")
        self.prefixo = self.casa / f"Games/umu/linix-{self.ID}"
        self.atalho = self.casa / f".local/share/applications/linix-{self.ID}.desktop"
        self.abrir = self.casa / f".local/share/linix/{self.ID}"
        self.programa = self.prefixo / self.ARQUIVOS[0]
        self.addCleanup(self.matar_sobras)

    def vivos(self):
        """PIDs de tudo o que nasceu neste teste: todos herdam o HOME temporário."""
        marca = f"HOME={self.casa}".encode()
        achados = []
        for ambiente in Path("/proc").glob("[0-9]*/environ"):
            try:
                if marca in ambiente.read_bytes().split(b"\0"):
                    achados.append(int(ambiente.parent.name))
            except OSError:
                pass
        return achados

    def matar_sobras(self):
        for pid in self.vivos():
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def assertSemProcessos(self):
        limite = time.monotonic() + 10
        while self.vivos():
            self.assertLess(time.monotonic(), limite, "sobrou processo")
            time.sleep(0.05)

    def instalar(self, **env):
        return self.item("instalar", f"jogos/{self.ID}", **env)

    def sobras(self):
        return list(self.casa.glob("Games/umu/*.exe"))

    def test_sucesso_cria_atalho_e_wrapper(self):
        for assinante in (assinante_novo(self.EMPRESA), assinante_antigo(self.EMPRESA)):
            with self.subTest(assinante):
                r = self.instalar(ASSINANTE=assinante)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(f'Exec="{self.abrir}"', self.atalho.read_text())
                self.assertTrue(os.access(self.abrir, os.X_OK))
                self.assertEqual(self.sobras(), [])
        verificar = Catalogo().itens[f"jogos/{self.ID}"].meta["verificar"]
        self.assertEqual(subprocess.run(["bash", "-c", verificar], env=self.env).returncode, 0)
        subprocess.run([str(self.abrir)], env=self.env, check=True)
        self.assertTrue(self.log().splitlines()[-1].endswith(f"com.usebottles.bottles {self.programa}"))

    def test_cada_loja_liga_os_proprios_ajustes(self):
        self.assertEqual(self.instalar().returncode, 0)
        subprocess.run([str(self.abrir)], env=self.env, check=True)
        execucoes = [l for l in self.log().splitlines() if l.startswith("flatpak run")]
        self.assertEqual(len(execucoes), 2)  # instalação e atalho
        for linha in execucoes:
            self.assertIn(f"--env=STORE={self.LOJA} ", linha)
            self.assertIn(f"--env=WINEPREFIX={self.prefixo} ", linha)

    def test_so_a_ubisoft_usa_o_certificado_proprio(self):
        self.assertEqual(self.instalar().returncode, 0)
        proprio = RAIZ / "dados/certificados/microsoft-identidade-2020.pem"
        ca = str(proprio) if self.ID == "ubisoft-connect" else "/etc/ssl/certs/ca-certificates.crt"
        self.assertIn(f"osslsigncode verify -CAfile {ca} -TSA-CAfile {ca} ", self.log())

    def test_assinatura_errada_nao_executa(self):
        empresa = self.EMPRESA.replace(",", r"\,")
        for env in ({"ASSINATURA": "1"}, {"ASSINANTE": assinante_antigo("Outra Empresa")},
                    {"ASSINANTE": assinante_novo(self.EMPRESA + " Falsa")},
                    {"ASSINANTE": rf"CN=x\,O={empresa}\,y,O=Outra,C=US"},
                    {"ASSINANTE": rf"CN=x\,O={empresa},O=Outra,C=US"}):
            with self.subTest(env):
                self.assertNotEqual(self.instalar(**env).returncode, 0)
                self.assertNotIn("flatpak run", self.log())
                self.assertFalse(self.prefixo.exists())

    def test_bloco_forjado_no_texto_do_assinante_nao_passa(self):
        for forjado in (assinante_antigo(self.EMPRESA), assinante_novo(self.EMPRESA)):
            with self.subTest(forjado):
                r = self.instalar(ASSINANTE=assinante_antigo("Atacante"), FORJADO=forjado)
                self.assertNotEqual(r.returncode, 0)
                self.assertNotIn("flatpak run", self.log())
                self.assertFalse(self.prefixo.exists())

    def aberto(self):
        """Um processo desta instalação, como a loja que o usuário deixou aberta."""
        processo = subprocess.Popen([str(self.cliente("jogo.exe"))], start_new_session=True,
                                    env={**self.env, "WINEPREFIX": f"{self.prefixo}/pfx/"})
        self.addCleanup(processo.wait)
        self.addCleanup(os.killpg, processo.pid, signal.SIGKILL)
        return processo

    def test_nao_instala_com_a_loja_aberta(self):
        processo = self.aberto()
        r = self.instalar()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(f"Feche o {self.NOME}", r.stderr)
        self.assertEqual(self.log(), "")
        self.assertIsNone(processo.poll())

    def test_nao_apaga_a_pasta_com_a_loja_aberta(self):
        self.assertEqual(self.instalar().returncode, 0)
        processo = self.aberto()
        mestre, escravo = pty.openpty()
        try:
            os.write(mestre, b"s\n")
            r = self.item("remover", f"jogos/{self.ID}", stdin=escravo, LINIX_SIM="0")
        finally:
            os.close(mestre)
            os.close(escravo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("está aberto", r.stdout)
        self.assertFalse(self.atalho.exists())
        self.assertTrue(self.programa.exists())
        self.assertIsNone(processo.poll())

    def test_sem_tela_falha_cedo(self):
        self.assertNotEqual(self.instalar(DISPLAY="").returncode, 0)
        self.assertEqual(self.log(), "")

    def test_falha_apaga_so_o_prefixo_novo(self):
        self.assertNotEqual(self.instalar(CODIGO="1", SEM_PROGRAMA="1").returncode, 0)
        self.assertFalse(self.prefixo.exists())
        self.assertFalse(self.atalho.exists())
        self.assertEqual(self.sobras(), [])
        (self.prefixo / "jogo").mkdir(parents=True)
        self.assertNotEqual(self.instalar(CODIGO="1", SEM_PROGRAMA="1").returncode, 0)
        self.assertTrue((self.prefixo / "jogo").is_dir())
        self.assertFalse(self.atalho.exists())

    def cliente(self, nome):
        arquivo = self.d / nome
        arquivo.write_text("#!/bin/bash\nsleep 30\n:\n")
        arquivo.chmod(0o755)
        return arquivo

    def cancelar(self, sinal):
        processo = subprocess.Popen(
            ["bash", str(RAIZ / "lib/item.sh"), "instalar", str(RAIZ / f"scripts/jogos/{self.ID}.sh")],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
            env={**self.env, "DEMORAR": "30", "CLIENTE": str(self.cliente("servico.exe"))})
        limite = time.monotonic() + 20
        while not (self.programa.exists() and len(self.vivos()) >= 4):
            self.assertLess(time.monotonic(), limite)
            time.sleep(0.05)
        os.killpg(processo.pid, sinal)  # como o Ctrl+C do terminal, que alcança o grupo todo
        self.assertNotEqual(processo.wait(timeout=20), 0)
        self.assertSemProcessos()

    def test_cancelar_apaga_o_prefixo_novo_sem_deixar_processo(self):
        for sinal in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(sinal.name):
                self.cancelar(sinal)
                self.assertFalse(self.prefixo.exists())
                self.assertFalse(self.atalho.exists())
                self.assertEqual(self.sobras(), [])

    def test_cancelar_preserva_o_prefixo_que_ja_existia(self):
        (self.prefixo / "jogo").mkdir(parents=True)
        self.cancelar(signal.SIGINT)
        self.assertTrue((self.prefixo / "jogo").is_dir())

    def remover(self, resposta=None, **env):
        """Instala e remove; com resposta, ela é digitada num terminal de verdade."""
        self.assertEqual(self.instalar().returncode, 0)
        if resposta is None:
            r = self.item("remover", f"jogos/{self.ID}", **env)
        else:
            mestre, escravo = pty.openpty()
            try:
                os.write(mestre, f"{resposta}\n".encode())
                r = self.item("remover", f"jogos/{self.ID}", stdin=escravo, **env)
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
            self.assertEqual(self.item("remover", f"jogos/{self.ID}", stdin=arquivo, LINIX_SIM="0").returncode, 0)
        self.assertTrue(self.prefixo.exists())
        self.assertTrue(self.remover("n", LINIX_SIM="0"))
        self.assertTrue(self.remover("", LINIX_SIM="0"))

    def test_remover_apaga_so_o_prefixo_quando_pedem(self):
        vizinho = self.casa / "Games/umu/outro-jogo"
        vizinho.mkdir(parents=True)
        self.assertFalse(self.remover("s", LINIX_SIM="0"))
        self.assertTrue(vizinho.is_dir())

    def test_sem_o_bottles_continua_instalado_e_removivel(self):
        self.assertEqual(self.instalar().returncode, 0)
        catalogo = Catalogo()
        item = catalogo.itens[f"jogos/{self.ID}"]
        with mock.patch.dict(os.environ, {**self.env, "SEM_BOTTLES": "1"}):
            instalado = subprocess.run(["bash", "-c", item.meta["verificar"]]).returncode == 0
        catalogo.aplicar_estado({item.id: instalado})
        self.assertEqual(pendentes([item], "remover"), [item])
        r = self.item("remover", item.id, SEM_BOTTLES="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.atalho.exists())
        self.assertTrue(self.prefixo.is_dir())
        self.assertIn(f'rm -rf "{self.prefixo}"', r.stdout)

    def test_wrapper_diz_o_que_fazer(self):
        self.assertEqual(self.instalar().returncode, 0)
        for env, orientacao in (({"SEM_BOTTLES": "1"}, "Instale o Bottles pelo Linix"),
                                ({}, f"Remova o {self.NOME} pelo Linix e instale de novo")):
            with self.subTest(orientacao):
                if not env:
                    self.programa.unlink()
                (self.d / "log").write_text("")
                r = subprocess.run([str(self.abrir)], env={**self.env, **env}, capture_output=True, text=True)
                self.assertEqual(r.returncode, 1)
                self.assertIn(orientacao, r.stderr)
                self.assertIn(orientacao, self.log())
                self.assertNotIn("flatpak run", self.log())

    def test_variaveis_do_ambiente_nao_mandam_no_trap(self):
        alheio = self.d / "alheio"
        alheio.touch()
        self.prefixo.mkdir(parents=True)
        r = self.instalar(CODIGO="1", SEM_PROGRAMA="1", PROTON_PREFIXO_NOVO="1", PROTON_EXE=str(alheio))
        self.assertNotEqual(r.returncode, 0)
        self.assertTrue(alheio.exists())
        self.assertTrue(self.prefixo.is_dir())

    def test_falha_na_fila_nao_impede_o_proximo(self):
        r = subprocess.run(["bash", str(RAIZ / "lib/fila.sh"), "instalar", f"jogos/{self.ID}", "multimidia/vlc"],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60,
                           env={**self.env, "CODIGO": "1", "SEM_PROGRAMA": "1"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("install -y vlc", self.log())


class LimiteComInstaladorQueNaoVolta:
    """EA e Ubisoft: o limite de tempo só apaga o que ficou pela metade."""

    def no_limite(self, **env):
        return self.instalar(DEMORAR="30", LINIX_PROTON_LIMITE="1", CLIENTE=str(self.cliente("cliente.exe")), **env)

    def test_limite_com_o_programa_completo_conclui(self):
        r = self.no_limite()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("O tempo acabou", r.stdout)
        self.assertTrue(self.atalho.exists() and self.programa.exists())
        self.assertSemProcessos()

    def test_limite_com_o_programa_incompleto_falha_e_limpa(self):
        r = self.no_limite(SEM_PROGRAMA="1")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("demorou demais", r.stderr)
        self.assertFalse(self.prefixo.exists() or self.atalho.exists())
        self.assertSemProcessos()


class TestEaApp(LimiteComInstaladorQueNaoVolta, LojaComProton, ComFalsos):
    ID, NOME, LOJA, EMPRESA = "ea-app", "EA app", "ea", "Electronic Arts, Inc."
    ARQUIVOS = ["drive_c/Program Files/Electronic Arts/EA Desktop/EA Desktop/EALauncher.exe"]

    def test_conclui_com_reinicio_pedido(self):
        self.assertEqual(self.instalar(CODIGO="3").returncode, 0)

    def test_demora_demais_tem_mensagem_propria(self):
        r = self.instalar(CODIGO="124", SEM_PROGRAMA="1")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("demorou demais (limite de 30 minutos)", r.stderr)
        self.assertFalse(self.prefixo.exists())

    def test_wrapper_escolhe_a_maior_versao(self):
        self.assertEqual(self.instalar().returncode, 0)
        programa = self.prefixo / "drive_c/Program Files/Electronic Arts/EA Desktop"
        for versao in ("13.9.0", "13.100.0", "13.20.0"):
            (programa / versao / "EA Desktop").mkdir(parents=True)
            (programa / versao / "EA Desktop/EALauncher.exe").touch()
        subprocess.run([str(self.abrir)], env=self.env, check=True)
        self.assertIn("/13.100.0/EA Desktop/EALauncher.exe", self.log().splitlines()[-1])


class TestUbisoft(LimiteComInstaladorQueNaoVolta, LojaComProton, ComFalsos):
    ID, NOME, LOJA = "ubisoft-connect", "Ubisoft Connect", "ubisoft"
    EMPRESA = "UBISOFT ENTERTAINMENT INC."
    ARQUIVOS = ["drive_c/Program Files (x86)/Ubisoft/Ubisoft Game Launcher/UbisoftConnect.exe"]

    def test_certificado_e_o_da_microsoft(self):
        texto = (RAIZ / "dados/certificados/microsoft-identidade-2020.pem").read_text()
        der = ssl.PEM_cert_to_DER_cert(texto[texto.index("-----BEGIN"):].strip())
        self.assertEqual(hashlib.sha256(der).hexdigest().upper(),
                         "5367F20C7ADE0E2BCA790915056D086B720C33C1FA2A2661ACF787E3292E1270")

    def test_indisponivel_onde_nao_da_para_conferir_a_assinatura(self):
        requer = Catalogo().itens["jogos/ubisoft-connect"].meta["requer"]
        for codinome, serve in (("jammy", True), ("noble", False), ("questing", False), ("resolute", True)):
            with self.subTest(codinome):
                roteiro = f'. "{RAIZ}/lib/linix.lib.sh"; codinome() {{ echo {codinome}; }}; {requer}'
                self.assertEqual(subprocess.run(["bash", "-c", roteiro], env=self.env).returncode == 0, serve)


class TestBattlenet(LojaComProton, ComFalsos):
    ID, NOME, LOJA = "battlenet", "Battle.net", "battlenet"
    EMPRESA = "Blizzard Entertainment, Inc."
    ARQUIVOS = ["drive_c/Program Files (x86)/Battle.net/Battle.net Launcher.exe",
                "drive_c/Program Files (x86)/Battle.net/Battle.net.exe"]

    def test_cliente_aberto_encerra_a_espera_e_nao_sobra_processo(self):
        inicio = time.monotonic()
        r = self.instalar(DEMORAR="30", CLIENTE=str(self.cliente("Battle.net.exe")))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertLess(time.monotonic() - inicio, 20)
        self.assertIn("A janela de login fecha", r.stdout)
        self.assertTrue(self.atalho.exists())
        self.assertSemProcessos()

    def test_limite_com_o_programa_completo_conclui(self):
        r = self.instalar(DEMORAR="30", LINIX_PROTON_LIMITE="2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("O tempo acabou", r.stdout)
        self.assertTrue(self.atalho.exists() and self.programa.exists())
        self.assertSemProcessos()

    def test_limite_com_o_programa_incompleto_falha_e_limpa(self):
        r = self.instalar(DEMORAR="30", LINIX_PROTON_LIMITE="2", CRIAR=self.ARQUIVOS[0])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("demorou demais", r.stderr)
        self.assertFalse(self.prefixo.exists() or self.atalho.exists())
        self.assertSemProcessos()

    def test_instalador_que_sai_com_o_programa_incompleto_falha(self):
        r = self.instalar(CODIGO="1", CRIAR=self.ARQUIVOS[0])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("(código 1), mas o Battle.net não ficou completo", r.stderr)
        self.assertFalse(self.prefixo.exists() or self.atalho.exists())
        (self.prefixo / "jogo").mkdir(parents=True)
        self.assertNotEqual(self.instalar(CODIGO="1", CRIAR=self.ARQUIVOS[0]).returncode, 0)
        self.assertTrue((self.prefixo / "jogo").is_dir())
        self.assertFalse(self.atalho.exists())

    def com_argumento_zero(self, programa):
        """Processo cujo nome é "bash", mas que mostra o caminho de Windows, como no Wine."""
        arquivo = self.d / "wine"
        arquivo.write_text(f"#!/bin/bash\nexec -a '{programa}' bash -c 'sleep 30; :'\n")
        arquivo.chmod(0o755)
        return str(arquivo)

    def test_reconhece_o_cliente_pelo_caminho_do_windows(self):
        cliente = self.com_argumento_zero(r"C:\Program Files (x86)\Battle.net\Battle.net.exe")
        r = self.instalar(DEMORAR="30", CLIENTE=cliente)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("A janela de login fecha", r.stdout)
        self.assertSemProcessos()

    def test_launcher_e_instalador_nao_passam_por_cliente(self):
        for programa in (r"C:\Program Files (x86)\Battle.net\Battle.net Launcher.exe",
                         r"Z:\home\x\Games\umu\battlenet-instalador.abc.exe"):
            with self.subTest(programa):
                r = self.instalar(DEMORAR="30", LINIX_PROTON_LIMITE="2", CLIENTE=self.com_argumento_zero(programa))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertNotIn("A janela de login fecha", r.stdout)

    def test_cliente_de_outra_instalacao_nao_conta_nem_e_fechado(self):
        outro = subprocess.Popen([str(self.cliente("Battle.net.exe"))], start_new_session=True,
                                 env={**self.env, "WINEPREFIX": f"{self.prefixo}-outro/pfx/"})
        self.addCleanup(outro.wait)
        self.addCleanup(os.killpg, outro.pid, signal.SIGKILL)
        r = self.instalar(DEMORAR="30", LINIX_PROTON_LIMITE="2")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("A janela de login fecha", r.stdout)
        self.assertIsNone(outro.poll())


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
