"""Idioma do sistema e touchpad, só com comandos falsos: nada muda na máquina."""
import subprocess
import unittest

import test_linix  # importa o módulo, e não as classes, para não repetir os testes dele

from catalogo import Catalogo

FORMATOS = ("NUMERIC", "TIME", "MONETARY", "PAPER", "NAME", "ADDRESS", "TELEPHONE", "MEASUREMENT",
            "IDENTIFICATION")
ANOTAR = 'echo "${0##*/} $*" >> "$REGISTRO"'


class TestIdioma(test_linix.ComFalsos):
    FALSOS = {
        "sudo": ANOTAR + '\n[ -n "$FALHA_APT" ] && [[ $* == *" install "* ]] && exit 100\n'
                         '[ "$1" = locale-gen ] && [ -n "$GERA" ] && echo "${2/UTF-8/utf8}" >> "$HOME/../locales"\nexit 0',
        "locale": 'if [ "$1" = -a ]; then cat "$HOME/../locales"; else cat "$HOME/../atual"; fi',
        "check-language-support": ANOTAR + '\necho "language-pack-gnome-pt hunspell-pt-br"',
        "busctl": ANOTAR + '\nexit "${BUSCTL:-0}"',
        "gsettings": ANOTAR,
        "flatpak": ANOTAR + '\necho "idioma do flatpak: $LANG $LANGUAGE" >> "$REGISTRO"',
    }

    def setUp(self):
        super().setUp()
        self.env.update(PATH=f"{self.d}/bin:/usr/bin:/bin", XDG_CURRENT_DESKTOP="ubuntu:GNOME",
                        DBUS_SESSION_BUS_ADDRESS="disabled:")
        self.locales("C", "POSIX", "en_US.utf8", "pt_BR.utf8", "de_DE.utf8")
        self.atual("en_US.UTF-8")

    def locales(self, *nomes):
        (self.d / "locales").write_text("".join(f"{n}\n" for n in nomes))

    def atual(self, tempo, **outros):
        valores = {f: outros.get(f, tempo) for f in FORMATOS}
        (self.d / "atual").write_text("LANG=en_US.UTF-8\n" +
                                      "".join(f'LC_{n}="{v}"\n' for n, v in valores.items()))

    def mudar(self, **env):
        return self.item("instalar", "sistema/idioma-portugues", **env)

    def gravado(self):
        linha = next(l for l in self.log().splitlines() if l.startswith("sudo update-locale "))
        return linha.split()[2:]

    def test_ordem_das_chamadas(self):
        self.locales("en_US.utf8")
        r = self.mudar(GERA="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        passos = ["apt-get -o DPkg::Lock::Timeout=300 update", "check-language-support -l pt_BR",
                  "install -y language-pack-pt language-pack-gnome-pt hunspell-pt-br",
                  "sudo locale-gen pt_BR.UTF-8", "sudo update-locale", "SetLanguage s pt_BR.UTF-8",
                  "SetFormatsLocale s pt_BR.UTF-8", "gsettings set org.gnome.system.locale region pt_BR.UTF-8",
                  "sudo flatpak update --system -y", "\nflatpak update --user -y"]
        log = self.log()
        posicoes = [log.index(p) for p in passos]
        self.assertEqual(posicoes, sorted(posicoes), log)
        self.assertEqual(self.gravado(), ["LANG=pt_BR.UTF-8", *(f"LC_{f}=pt_BR.UTF-8" for f in FORMATOS),
                                          "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LC_CTYPE", "LC_COLLATE"])
        self.assertIn("entre de novo", r.stdout)
        self.assertIn("idioma do flatpak: pt_BR.UTF-8 pt\n", log)

    def test_cada_item_pede_o_seu_idioma(self):
        self.locales("en_US.utf8", "es_ES.utf8")
        for item, codigo in (("ingles", "en_US"), ("espanhol", "es_ES")):
            with self.subTest(item):
                (self.d / "log").write_text("")
                r = self.item("instalar", f"sistema/idioma-{item}")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(f"LANG={codigo}.UTF-8", self.gravado())

    def test_falha_do_apt_nao_muda_o_idioma(self):
        self.assertNotEqual(self.mudar(FALHA_APT="1").returncode, 0)
        for proibido in ("update-locale", "busctl", "gsettings", "flatpak"):
            self.assertNotIn(proibido, self.log())

    def test_locale_que_nao_foi_gerado_nao_muda_o_idioma(self):
        self.locales("en_US.utf8")
        r = self.mudar()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("locale-gen", self.log())
        for proibido in ("update-locale", "busctl", "gsettings"):
            self.assertNotIn(proibido, self.log())

    def test_nao_ou_sem_resposta_mantem_os_formatos(self):
        self.atual("de_DE.UTF-8", MONETARY="en_US.UTF-8", PAPER="xx_XX.UTF-8")
        (self.d / "resposta").write_text("n\n")
        for resposta in (self.d / "resposta", "/dev/null"):
            with self.subTest(str(resposta)), open(resposta) as entrada:
                (self.d / "log").write_text("")
                r = self.mudar(stdin=entrada, LINIX_SIM="0")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                gravado = self.gravado()
                self.assertIn("LANG=pt_BR.UTF-8", gravado)
                self.assertIn("LC_TIME=de_DE.UTF-8", gravado)
                self.assertIn("LC_MONETARY=en_US.UTF-8", gravado)
                self.assertIn("LC_PAPER=de_DE.UTF-8", gravado)  # o inválido segue o LC_TIME
                self.assertIn("SetLanguage s pt_BR.UTF-8", self.log())
                # Estas igualariam todos os formatos.
                self.assertNotIn("SetFormatsLocale", self.log())
                self.assertNotIn("region", self.log())

    def test_pergunta_se_qualquer_formato_for_mudar(self):
        self.atual("pt_BR.UTF-8", MONETARY="en_US.UTF-8")
        self.assertEqual(self.mudar(LINIX_SIM="0").returncode, 0)  # sem resposta: mantém
        self.assertIn("LC_MONETARY=en_US.UTF-8", self.gravado())

    def test_formatos_ja_no_idioma_novo_nao_perguntam(self):
        self.atual("pt_BR.UTF-8")
        self.assertEqual(self.mudar(LINIX_SIM="0").returncode, 0)
        self.assertIn("SetFormatsLocale s pt_BR.UTF-8", self.log())  # sem resposta, a pergunta impediria isto

    def test_conta_que_nao_muda_avisa_do_lang_antigo(self):
        (self.casa / ".pam_environment").write_text("LANG DEFAULT=en_US.UTF-8\n")
        self.assertNotIn("~/.pam_environment", self.mudar().stdout)
        self.assertIn("~/.pam_environment", self.mudar(BUSCTL="1").stdout)

    def test_formato_c_ou_invalido_usa_o_novo_sem_perguntar(self):
        for tempo in ("C", "C.UTF-8", "POSIX", "xx_XX.UTF-8", ""):
            with self.subTest(tempo):
                (self.d / "log").write_text("")
                self.atual(tempo)
                self.assertEqual(self.mudar(LINIX_SIM="0").returncode, 0)
                self.assertIn("LC_TIME=pt_BR.UTF-8", self.gravado())

    def test_sem_accountsservice_termina_com_aviso(self):
        r = self.mudar(BUSCTL="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("idioma da sua conta", r.stdout)
        self.assertIn("region pt_BR.UTF-8", self.log())

    def test_avisa_o_que_fixa_o_idioma_sem_editar(self):
        conteudos = {".profile": "export LANG=en_US.UTF-8\n", ".bashrc": "LC_ALL=C\n",
                     ".zshrc": "# export LANG=x\n", ".pam_environment": "LC_MESSAGES DEFAULT=en_US.UTF-8\n"}
        for nome, texto in conteudos.items():
            (self.casa / nome).write_text(texto)
        r = self.mudar(XDG_CURRENT_DESKTOP="KDE")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for nome in (".profile", ".bashrc", ".pam_environment"):
            self.assertIn(f"~/{nome} fixa", r.stdout)
        self.assertNotIn("~/.zshrc", r.stdout)
        self.assertIn("No KDE", r.stdout)
        self.assertEqual({a.name: a.read_text() for a in self.casa.iterdir()}, conteudos)

    def test_nao_toca_em_teclado_nem_pastas(self):
        (self.casa / "Documents").mkdir()
        self.assertEqual(self.mudar().returncode, 0)
        for proibido in ("input-sources", "keyboard", "localectl", "user-dirs"):
            self.assertNotIn(proibido, self.log())
        self.assertEqual([a.name for a in self.casa.iterdir()], ["Documents"])

    def test_codigo_invalido_nao_chega_no_apt(self):
        for codigo in ("", "pt", "pt-BR", "pt_BR.UTF-8", "PT_br", "pt_BR;reboot"):
            with self.subTest(codigo):
                r = subprocess.run(["bash", "-c", '. "$LINIX_RAIZ/lib/linix.lib.sh"; . "$LINIX_RAIZ/lib/idioma.sh"; '
                                    'idioma_mudar "$1"', "-", codigo], env=self.env, capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(self.log(), "")


class TestTouchpad(test_linix.ComFalsos):
    ITEM = "sistema/touchpad-mouse"
    FALSOS = {
        **test_linix.ComFalsos.FALSOS,
        "gsettings": 'v="$HOME/../valor"\ncase "$1" in\n'
                     'writable) [ -z "$SEM_CHAVE" ] ;;\n'
                     'range) [ -z "$SEM_CHAVE" ] && printf "enum\\n\'enabled\'\\n\'disabled-on-external-mouse\'\\n" ;;\n'
                     'get) cat "$v" ;;\n'
                     'set) [ -n "$NAO_PEGA" ] || echo "\'$4\'" > "$v" ;;\n'
                     'reset) echo "\'enabled\'" > "$v" ;;\nesac',
        "udevadm": '[ -n "$SEM_TOUCHPAD" ] || echo "E: ID_INPUT_TOUCHPAD=1"',
    }

    def setUp(self):
        super().setUp()
        self.env["XDG_CURRENT_DESKTOP"] = "ubuntu:GNOME"
        self.valor("enabled")

    def valor(self, novo=None):
        arquivo = self.d / "valor"
        if novo:
            arquivo.write_text(f"'{novo}'\n")
        return arquivo.read_text().strip().strip("'")

    def passa(self, chave, **env):
        teste = Catalogo().itens[self.ITEM].meta[chave]
        return subprocess.run(["bash", "-c", teste], env={**self.env, **env}, capture_output=True).returncode == 0

    def test_instalar_e_remover(self):
        self.assertFalse(self.passa("verificar"))
        r = self.item("instalar", self.ITEM)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.valor(), "disabled-on-external-mouse")
        self.assertTrue(self.passa("verificar"))
        self.assertEqual(self.item("remover", self.ITEM).returncode, 0)
        self.assertEqual(self.valor(), "enabled")

    def test_remover_preserva_outra_escolha(self):
        self.valor("disabled")
        self.assertEqual(self.item("remover", self.ITEM).returncode, 0)
        self.assertEqual(self.valor(), "disabled")

    def test_erro_se_o_valor_nao_pegou(self):
        for falha in ("NAO_PEGA", "SEM_CHAVE"):
            with self.subTest(falha):
                self.assertNotEqual(self.item("instalar", self.ITEM, **{falha: "1"}).returncode, 0)

    def test_requer_touchpad_e_chave(self):
        self.assertTrue(self.passa("requer"))
        self.assertFalse(self.passa("requer", SEM_TOUCHPAD="1"))
        self.assertFalse(self.passa("requer", SEM_CHAVE="1"))
        self.assertFalse(self.passa("requer", XDG_CURRENT_DESKTOP="KDE"))


if __name__ == "__main__":
    unittest.main()
