"""O "Atualizar tudo" também alcança os Craft Apps instalados. Nada é instalado nem baixado."""
import os
import unittest

import test_linix  # o módulo, não as classes: senão os testes dele rodariam de novo

# dpkg-query só conhece os pacotes listados em $INSTALADOS; curl falha como um GitHub fora do ar.
FALSOS = {
    **test_linix.ComFalsos.FALSOS,
    "dpkg-query": '''for p; do :; done
case " $INSTALADOS " in *" $p "*) ;; *) exit 1 ;; esac
case "$*" in *Status*) echo installed ;; *) echo 1.0.0 ;; esac''',
    "curl": 'echo "curl $*" >> "$REGISTRO"; exit 22',
    "flatpak": 'echo "flatpak $*" >> "$REGISTRO"',
    "snap": "",
    "sudo": 'echo "$*" >> "$REGISTRO"; [ -z "$FALHAR" ] || [[ $* != *"$FALHAR"* ]]',
}
AVISO = "Reinicie para concluir a atualização."


class TestAtualizarTudo(test_linix.ComFalsos):
    FALSOS = FALSOS

    def atualizar(self, instalados="", falhar=""):
        # O aviso depende de um arquivo desta máquina: o teste aponta para um que ele controla.
        reinicio = self.d / "reboot-required"
        reinicio.touch()
        original = (test_linix.RAIZ / "scripts/sistema/atualizar.sh").read_text()
        self.assertIn("/var/run/reboot-required", original)
        copia = self.d / "atualizar.sh"
        copia.write_text(original.replace("/var/run/reboot-required", str(reinicio)))
        item = os.path.relpath(copia.with_suffix(""), test_linix.RAIZ / "scripts")
        return self.item("instalar", item, INSTALADOS=instalados, FALHAR=falhar)

    def test_sem_craft_instalado_nao_acessa_a_rede(self):
        r = self.atualizar()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("curl", self.log())
        self.assertIn(AVISO, r.stdout)

    def test_falha_de_uma_parte_nao_impede_as_outras(self):
        for parte in ("full-upgrade", "flatpak update", "snap refresh"):
            with self.subTest(parte):
                (self.d / "log").write_text("")
                r = self.atualizar(instalados="filmcraft", falhar=parte)
                self.assertNotEqual(r.returncode, 0)
                for esperado in ("full-upgrade", "flatpak update --user", "snap refresh", "curl "):
                    self.assertIn(esperado, self.log())
                self.assertIn(AVISO, r.stdout)

    def test_falha_num_craft_nao_impede_o_resto_nem_o_aviso(self):
        r = self.atualizar(instalados="filmcraft photocraft")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("snap refresh", self.log())
        self.assertEqual(self.log().count("curl "), 2)  # o segundo é tentado mesmo com o primeiro falhando
        self.assertIn(AVISO, r.stdout)


if __name__ == "__main__":
    unittest.main()
