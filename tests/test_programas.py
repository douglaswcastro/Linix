"""Navegadores, mensageiros e ferramentas. Nada é instalado: os comandos são falsos."""
import os
import pty
import subprocess
import unittest

import test_linix  # o módulo, e não as classes, para os testes dele não rodarem duas vezes
from test_linix import RAIZ, Catalogo


class Falsos(test_linix.ComFalsos):
    FALSOS = {
        **test_linix.ComFalsos.FALSOS,
        "apt-cache": '[ -z "$COM_REPO" ] || echo "  Candidate: 1.0"',
        "dpkg-query": 'for p in $INSTALADOS; do [ "${!#}" != "$p" ] || printf installed; done',
        "snap": '[ -n "$COM_SNAP" ]',
        "flatpak": '[ "$2" != --user ] && [ -n "$COM_FLATPAK" ]',
        "systemctl": "",
        "lspci": '[ -z "$COM_NVIDIA" ] || echo "01:00.0 VGA: NVIDIA Corporation"',
        "nvidia-smi": '[ -z "$SEM_DRIVER" ]',
        "getconf": 'echo "glibc ${GLIBC:-2.39}"',
    }

    def setUp(self):
        super().setUp()
        self.env.update(PATH=f"{self.d}/bin:/usr/bin:/bin", SHELL="/usr/bin/zsh", INSTALADOS="", COM_REPO="",
                        COM_SNAP="", COM_FLATPAK="", COM_NVIDIA="", SEM_DRIVER="")

    def passa(self, item, chave="verificar", **env):
        teste = Catalogo().itens[item].meta[chave]
        return subprocess.run(["bash", "-c", f'. "{RAIZ}/lib/linix.lib.sh"\n{teste}'], env={**self.env, **env},
                              capture_output=True).returncode == 0

    def certo(self, acao, item, **env):
        r = self.item(acao, item, **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r


class TestFirefox(Falsos):
    FORMATOS = {"snap": ({"COM_SNAP": "1"}, "snap remove firefox"),
                "apt": ({"INSTALADOS": "firefox"}, "apt-get -o DPkg::Lock::Timeout=300 remove -y firefox"),
                "flatpak": ({"COM_FLATPAK": "1"}, "flatpak uninstall --system -y org.mozilla.firefox")}

    def test_reconhece_e_remove_cada_formato(self):
        self.assertFalse(self.passa("internet/firefox"))
        for nome, (env, comando) in self.FORMATOS.items():
            with self.subTest(nome):
                (self.d / "log").write_text("")
                self.assertTrue(self.passa("internet/firefox", **env))
                self.certo("remover", "internet/firefox", **env)
                self.assertIn(comando, self.log())
                self.assertEqual(len(self.log().splitlines()), 1)

    def test_snap_so_sai_com_confirmacao(self):
        r = self.item("remover", "internet/firefox", COM_SNAP="1", LINIX_SIM="0")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("favoritos, senhas", r.stdout)
        self.assertEqual(self.log(), "")

    def test_com_os_tres_o_snap_sai_primeiro(self):
        self.certo("remover", "internet/firefox", COM_SNAP="1", INSTALADOS="firefox", COM_FLATPAK="1")
        linhas = self.log().splitlines()
        self.assertEqual(len(linhas), 3)
        for linha, (_, comando) in zip(linhas, self.FORMATOS.values()):
            self.assertTrue(linha.endswith(comando), linha)


class TestControles(Falsos):
    def test_com_a_steam_da_valve_nao_instala_o_steam_devices(self):
        self.certo("instalar", "jogos/controles", INSTALADOS="steam-launcher")
        self.assertIn("install -y jstest-gtk", self.log())
        self.assertNotIn("steam-devices", self.log())
        self.assertTrue(self.passa("jogos/controles", INSTALADOS="steam-launcher jstest-gtk"))

    def test_sem_a_steam_instala_os_dois_e_remove_so_o_testador(self):
        self.certo("instalar", "jogos/controles")
        self.assertIn("install -y jstest-gtk steam-devices", self.log())
        (self.d / "log").write_text("")
        self.certo("remover", "jogos/controles", INSTALADOS="jstest-gtk steam-devices")
        self.assertIn("remove -y jstest-gtk", self.log())
        self.assertNotIn("steam-devices", self.log())


class TestOllama(Falsos):
    ITEM = "desenvolvimento/ollama"

    def instalar(self, **env):
        instalador = self.d / "ollama.sh"
        instalador.write_text('touch "$HOME/rodou"\n')
        return self.item("instalar", self.ITEM, BAIXADO=str(instalador), **env)

    def test_placa_nvidia_sem_driver_para_antes_de_tudo(self):
        r = self.instalar(COM_NVIDIA="1", SEM_DRIVER="1")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("NVIDIA", r.stderr)
        self.assertEqual(self.log(), "")
        self.assertFalse((self.casa / "rodou").exists())

    def test_instala_com_driver_ou_sem_placa(self):
        for env in ({"COM_NVIDIA": "1"}, {"SEM_DRIVER": "1"}):
            with self.subTest(env):
                (self.casa / "rodou").unlink(missing_ok=True)
                r = self.instalar(**env)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertTrue((self.casa / "rodou").exists())

    def remover_no_terminal(self, resposta, **env):
        mestre, escravo = pty.openpty()
        try:
            os.write(mestre, resposta)
            self.certo("remover", self.ITEM, stdin=escravo, **env)
        finally:
            os.close(mestre)
            os.close(escravo)

    def test_com_s_os_modelos_ficam(self):
        self.remover_no_terminal(b"s\n", LINIX_SIM="1")
        self.assertIn("rm -rf /usr/local/lib/ollama", self.log())
        self.assertNotIn("rm -rf /usr/share/ollama", self.log())

    def test_sem_terminal_os_modelos_ficam(self):
        self.certo("remover", self.ITEM, LINIX_SIM="0")
        self.assertNotIn("rm -rf /usr/share/ollama", self.log())

    def test_os_modelos_saem_quando_a_pessoa_pede(self):
        self.remover_no_terminal(b"s\n", LINIX_SIM="0")
        self.assertIn("rm -rf /usr/share/ollama/.ollama/models", self.log())


class TestRepositorios(Falsos):
    def test_anydesk_e_signal_nao_cadastram_o_que_ja_existe(self):
        for item in ("internet/anydesk", "internet/signal"):
            with self.subTest(item):
                (self.d / "log").write_text("")
                self.certo("instalar", item, COM_REPO="1")
                self.assertNotIn("sources.list.d", self.log())

    def test_anydesk_e_signal_cadastram_o_que_falta(self):
        for item in ("internet/anydesk", "internet/signal"):
            with self.subTest(item):
                self.certo("instalar", item)
                self.assertIn(f"tee /etc/apt/sources.list.d/{item.split('/')[1]}.list", self.log())

    def test_edge_e_chatgpt_deixam_o_cadastro_para_o_pacote(self):
        for item, pacote in (("internet/edge", "microsoft-edge-stable"), ("internet/chatgpt", "chatgpt")):
            with self.subTest(item):
                (self.d / "log").write_text("")
                self.certo("instalar", item)
                self.certo("remover", item, INSTALADOS=pacote)
                self.assertIn(f"remove -y {pacote}", self.log())
                self.assertNotIn("sources.list", self.log())
                self.assertNotIn("keyring", self.log())

    def test_chatgpt_exige_ubuntu_24_04(self):
        self.assertTrue(self.passa("internet/chatgpt", "requer"))
        self.assertFalse(self.passa("internet/chatgpt", "requer", GLIBC="2.35"))


class TestBun(Falsos):
    def test_instala_para_bash_e_zsh_e_remove_so_o_binario(self):
        instalador = self.d / "bun.sh"
        instalador.write_text('mkdir -p "$BUN_INSTALL/bin"\n'
                              'printf "#!/bin/sh\\necho oi\\n" > "$BUN_INSTALL/bin/bun"\n'
                              'chmod +x "$BUN_INSTALL/bin/bun"\n'
                              'command -v bun > "$HOME/no-path"\n')  # com isso o real não edita os .rc
        (self.casa / ".bashrc").write_text("# meu\n")
        self.certo("instalar", "desenvolvimento/bun", BAIXADO=str(instalador))
        self.assertEqual((self.casa / "no-path").read_text().strip(), f"{self.casa}/.bun/bin/bun")
        global_ = self.casa / ".bun/bin/global"  # como o "bun add -g" faria
        global_.write_text("#!/bin/sh\necho global\n")
        global_.chmod(0o755)
        for rc in (".bashrc", ".zshrc"):
            with self.subTest(rc):
                r = subprocess.run(["bash", "-c", f'. "$HOME/{rc}"; bun; global'], env=self.env, capture_output=True, text=True)
                self.assertEqual(r.stdout, "oi\nglobal\n")
        self.certo("remover", "desenvolvimento/bun")
        self.assertFalse((self.casa / ".bun/bin/bun").exists())
        self.assertTrue(global_.exists())


if __name__ == "__main__":
    unittest.main()
