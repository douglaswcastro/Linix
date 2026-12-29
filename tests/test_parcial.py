"""Item incompleto (cabeçalho "parcial"): só parte dele está na máquina e dá para remover.

Nada é instalado: os comandos são os falsos de test_linix."""
import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_linix import RAIZ, ComFalsos  # noqa: E402  (também põe app/ no sys.path)

import main  # noqa: E402
from catalogo import Catalogo, contagem, pendentes  # noqa: E402


class TestParcial(ComFalsos):
    ITEM = "desenvolvimento/claude-code"
    FALSOS = {**ComFalsos.FALSOS, "dpkg-query": '[ -z "$COM_APP" ] || printf installed'}

    def setUp(self):
        super().setUp()
        self.env["PATH"] = f"{self.d}/bin:/usr/bin:/bin"
        self.catalogo = Catalogo()
        self.claude = self.catalogo.itens[self.ITEM]

    def detectar(self, comando, app):
        binario = self.casa / ".local/bin/claude"
        if comando:
            binario.parent.mkdir(parents=True, exist_ok=True)
            binario.write_text("#!/bin/sh\n")
            binario.chmod(0o755)
        with mock.patch.dict(os.environ, {**self.env, "COM_APP": "1" if app else ""}):
            teste = f'. "{RAIZ}/lib/linix.lib.sh"\n{self.claude.meta["verificar"]}'
            estado = {self.ITEM: subprocess.run(["bash", "-c", teste], capture_output=True).returncode == 0}
            self.catalogo.aplicar_estado(estado, parciais=self.catalogo.detectar_parciais(estado))

    def conferir(self, instalado, parcial):
        self.assertEqual((self.claude.instalado, self.claude.parcial), (instalado, parcial))
        self.assertEqual(pendentes([self.claude], "instalar"), [] if instalado else [self.claude])
        self.assertEqual(pendentes([self.claude], "remover"), [self.claude] if instalado or parcial else [])
        self.assertEqual(contagem([self.claude]), (int(instalado), 1))

    def test_so_o_comando(self):
        self.detectar(comando=True, app=False)
        self.conferir(instalado=False, parcial=True)

    def test_so_o_aplicativo(self):
        self.detectar(comando=False, app=True)
        self.conferir(instalado=False, parcial=True)

    def test_completo(self):
        self.detectar(comando=True, app=True)
        self.conferir(instalado=True, parcial=False)

    def test_nenhum(self):
        self.detectar(comando=False, app=False)
        self.conferir(instalado=False, parcial=False)

    def test_remover_so_o_aplicativo_e_so_o_comando(self):
        self.assertEqual(self.item("remover", self.ITEM, COM_APP="1").returncode, 0)
        self.assertIn("remove -y claude-desktop", self.log())
        (self.d / "log").write_text("")
        self.detectar(comando=True, app=False)
        self.assertEqual(self.item("remover", self.ITEM).returncode, 0)
        self.assertFalse((self.casa / ".local/bin/claude").exists())
        self.assertEqual(self.log(), "")

    def test_impedimento_nao_prende_o_que_sobrou(self):
        self.catalogo.aplicar_estado({self.ITEM: False}, {self.ITEM: "motivo"}, {self.ITEM})
        self.assertEqual(pendentes([self.claude], "instalar"), [])
        self.assertEqual(pendentes([self.claude], "remover"), [self.claude])

    def test_so_testa_quem_declara_a_chave_e_nao_esta_instalado(self):
        declaram = {i.id for i in self.catalogo.itens.values() if "parcial" in i.meta}
        nada = dict.fromkeys(self.catalogo.itens, False)
        with mock.patch("catalogo._verificar", return_value=True):
            self.assertEqual(self.catalogo.detectar_parciais(nada), declaram)
            self.assertEqual(self.catalogo.detectar_parciais(dict.fromkeys(nada, True)), set())

    def test_item_sem_a_chave_nao_muda(self):
        vlc = self.catalogo.itens["multimidia/vlc"]
        self.assertNotIn("parcial", vlc.meta)
        self.catalogo.aplicar_estado({vlc.id: False})
        self.assertFalse(vlc.parcial)
        self.assertEqual(pendentes([vlc], "remover"), [])
        self.assertEqual(pendentes([vlc], "instalar"), [vlc])

    def test_listar_marca_o_incompleto(self):
        self.claude.parcial = True
        with mock.patch("sys.stdout", new_callable=io.StringIO) as saida:
            main.mostrar([self.claude])
        self.assertTrue(saida.getvalue().startswith(f"  ◐ {self.ITEM}"), saida.getvalue())


if __name__ == "__main__":
    unittest.main()
