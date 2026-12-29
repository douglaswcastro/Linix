"""Traduções: confere os TSV contra os textos usados no código e testa a cadeia toda.

Para listar o que falta traduzir: python3 tests/test_traducao.py --faltam en"""
import ast
import os
import pty
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "app"), str(RAIZ / "tests")]
import idioma  # noqa: E402
import test_linix  # noqa: E402  (o módulo, e não as classes, para não repetir os testes dele)
from catalogo import ler_cabecalho  # noqa: E402

COBERTURA_COMPLETA = True  # ligar quando as traduções estiverem completas
IDIOMAS = idioma.TRADUZIDOS
ARQUIVOS = ("interface", "catalogo", "terminal")

# Uma função de mensagem em posição de comando, e uma palavra do shell.
_CHAMADA = re.compile(r"(?:^|&&|\|\||[;{(|)!]|\b(?:then|do|else|if|elif)\b)[ \t]*"
                      r"(?:info|ok|aviso|erro|falhar|perguntar|t)[ \t]+(?=[\"'$])", re.M)
_PALAVRA = re.compile(r"""[ \t]*("(?:\$\([^)]*\)|\\.|[^"\\])*"|'[^']*'|[^\s;|&)}<>"']+)""", re.S)
_VARIAVEL = re.compile(r"\$\([^)]*\)|\$\{[^}]*\}|\$\w+|\$[@*#?]|`[^`]*`")


def marcadores(texto):
    return Counter(re.findall(r"%[%s]|\{[^{}]*\}", texto))


def chamadas_shell(codigo):
    """(texto ou None se tiver variável, número de valores, palavra original) de cada mensagem."""
    codigo = re.sub(r"^[ \t]*#.*$", "", codigo, flags=re.M).replace("\\\n", " ")
    for chamada in _CHAMADA.finditer(codigo):
        palavras, posicao = [], chamada.end()
        while achado := _PALAVRA.match(codigo, posicao):
            palavras.append(achado[1])
            posicao = achado.end()
        if not palavras:
            continue
        primeira = palavras[0]
        aspas = primeira[0] if primeira[0] in "\"'" else ""
        texto = primeira[1:-1] if aspas else primeira
        if aspas != "'":
            if re.search(r"(?<!\\)[$`]", texto):
                # Só variáveis ("$id") não há o que traduzir.
                if any(c.isalpha() for c in _VARIAVEL.sub("", texto)):
                    yield None, len(palavras) - 1, primeira
                continue
            texto = re.sub(r"\\([\"\\$`])", r"\1", texto)
        yield texto, len(palavras) - 1, primeira


def arquivos_shell():
    return [RAIZ / "linix.sh", RAIZ / "otimizar-ubuntu-geral.sh", *sorted((RAIZ / "lib").glob("*.sh")), *sorted((RAIZ / "scripts").glob("*/*.sh"))]


def chaves_terminal():
    """(chaves, mensagens que ainda misturam texto e variável)."""
    chaves, por_converter = set(), []
    for arquivo in arquivos_shell():
        for texto, _, original in chamadas_shell(arquivo.read_text(encoding="utf-8")):
            if texto is None:
                por_converter.append(f"{arquivo.relative_to(RAIZ)}: {original}")
            elif texto:
                chaves.add(texto)
    return chaves, por_converter


def chaves_app():
    """(chaves de t("..."), chamadas com f-string, que nunca seriam traduzidas)."""
    chaves, erradas = set(), []
    for arquivo in sorted((RAIZ / "app").glob("*.py")):
        for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
            if not (isinstance(no, ast.Call) and no.args and getattr(no.func, "id", getattr(no.func, "attr", "")) == "t"):
                continue
            primeiro = no.args[0]
            if isinstance(primeiro, ast.Constant) and isinstance(primeiro.value, str):
                chaves.add(primeiro.value)
            elif isinstance(primeiro, ast.JoinedStr):
                erradas.append(f"{arquivo.name}:{no.lineno}")
    return chaves, erradas


def chaves_catalogo():
    chaves = set()
    for pasta, campos in (("scripts/*/*.sh", ("nome", "descricao", "confirmar", "requer_aviso")),
                          ("perfis/*.txt", ("nome", "descricao"))):
        for arquivo in RAIZ.glob(pasta):
            meta = ler_cabecalho(arquivo)
            chaves.update(meta[c] for c in campos if meta.get(c))
    for conf in RAIZ.glob("scripts/*/categoria.conf"):
        dados = dict(l.split(": ", 1) for l in conf.read_text(encoding="utf-8").splitlines() if ": " in l)
        chaves.update((dados["nome"], dados["descricao"]))
    return chaves


def chaves_usadas():
    catalogo = chaves_catalogo()
    # O que o catálogo e a interface usam mora só em catalogo.tsv.
    return {"interface": chaves_app()[0] - catalogo, "catalogo": catalogo, "terminal": chaves_terminal()[0]}


def traducoes(lingua, nome):
    return list(idioma.pares(RAIZ / "dados" / "idiomas" / lingua / f"{nome}.tsv"))


def faltando(lingua):
    usadas = chaves_usadas()
    return {nome: sorted(usadas[nome] - {c for c, _ in traducoes(lingua, nome)}) for nome in ARQUIVOS}


class TestTSV(unittest.TestCase):
    def test_formato(self):
        for lingua in IDIOMAS:
            for nome in ARQUIVOS:
                texto = (RAIZ / "dados/idiomas" / lingua / f"{nome}.tsv").read_text(encoding="utf-8")
                self.assertNotIn("\r", texto)
                for numero, linha in enumerate(texto.split("\n"), 1):
                    if linha and not linha.startswith("#"):
                        with self.subTest(f"{lingua}/{nome}.tsv:{numero}"):
                            self.assertEqual(linha.count("\t"), 1)
                            self.assertTrue(all(linha.split("\t")), "chave ou tradução vazia")
                            self.assertRegex(linha, r"^(?:[^\\]|\\[n\\])*$", "só valem \\n e \\\\")

    def test_chaves_e_marcadores(self):
        usadas = chaves_usadas()
        for lingua in IDIOMAS:
            for nome in ARQUIVOS:
                with self.subTest(f"{lingua}/{nome}.tsv"):
                    chaves = [c for c, _ in traducoes(lingua, nome)]
                    self.assertEqual([c for c, n in Counter(chaves).items() if n > 1], [], "chave repetida")
                    self.assertEqual(sorted(set(chaves) - usadas[nome]), [], "chave que o código não usa")
                    for chave, traducao in traducoes(lingua, nome):
                        self.assertEqual(marcadores(traducao), marcadores(chave), chave)
                        if nome == "terminal" and "%s" in chave:  # vira formato do printf
                            self.assertNotIn("%", re.sub(r"%[%s]", "", traducao), chave)
            with self.subTest(f"{lingua}: interface e catálogo se juntam"):
                repetidas = {c for c, _ in traducoes(lingua, "interface")} & {c for c, _ in traducoes(lingua, "catalogo")}
                self.assertEqual(repetidas, set())

    def test_uso_no_codigo(self):
        self.assertEqual(chaves_app()[1], [], "use t(\"... {campo}\", campo=valor), não f-string")
        for arquivo in arquivos_shell():
            for texto, valores, original in chamadas_shell(arquivo.read_text(encoding="utf-8")):
                if valores:  # com valores, o texto é o formato do printf
                    with self.subTest(f"{arquivo.name}: {original}"):
                        self.assertIsNotNone(texto, "os valores vão nos argumentos, não dentro do texto")
                        self.assertEqual(marcadores(texto)["%s"], valores)

    @unittest.skipUnless(COBERTURA_COMPLETA, "traduções ainda incompletas; veja COBERTURA_COMPLETA")
    def test_cobertura_completa(self):
        self.assertEqual(chaves_terminal()[1], [], "mensagens com variável dentro do texto")
        for lingua in IDIOMAS:
            for nome, chaves in faltando(lingua).items():
                with self.subTest(f"{lingua}/{nome}.tsv"):
                    self.assertEqual(chaves, [])

    def test_extrator(self):
        codigo = '''# info "comentário"
  [ -n "$a" ] || falhar "Falhou: \\"x\\"."
  flatpak info "$id"; registrar ok "$id"; ok "$id"
  x) aviso "A %s e %s" "$1" "$2" ;;
  if perguntar "Continuar?"; then echo "$(t "Sim")"; fi
  info "Baixando $1"
'''
        self.assertEqual([(t, n) for t, n, _ in chamadas_shell(codigo)],
                         [('Falhou: "x".', 0), ("A %s e %s", 2), ("Continuar?", 0), ("Sim", 0), (None, 0)])


class TestShell(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.d = Path(pasta.name)
        (self.d / "lib").mkdir()
        shutil.copy(RAIZ / "lib/linix.lib.sh", self.d / "lib")
        (self.d / "dados/idiomas/en").mkdir(parents=True)
        (self.d / "dados/idiomas/en/terminal.tsv").write_text(
            "# comentário\nOlá\tHello\nDe %s para %s\tFrom %s to %s\n100%\t100 percent\n"
            "Uma\\nDuas \\\\n\tOne\\nTwo \\\\n\nApagar?\tDelete?\n", encoding="utf-8")

    def rodar(self, comando, lingua="en", entrada=""):
        ambiente = {**os.environ, "LINIX_IDIOMA": lingua, "LINIX_SIM": "0"}
        # Caminho relativo e troca de pasta, como fazem os scripts.
        roteiro = f"set -euo pipefail; . lib/linix.lib.sh; cd /; {comando}"
        r = subprocess.run(["bash", "-c", roteiro], cwd=self.d, env=ambiente, input=entrada,
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_traduz_e_volta_ao_portugues(self):
        comando = r"""info "Olá"; ok "Sem tradução"; aviso "De %s para %s" 'a b' '%x'; info "100%"; t $'Uma\nDuas \\n'"""
        self.assertEqual(self.rodar(comando),
                         "\033[1;96m::\033[0m Hello\n\033[1;32m✔\033[0m Sem tradução\n"
                         "\033[1;33m!\033[0m From a b to %x\n\033[1;96m::\033[0m 100 percent\nOne\nTwo \\n")
        self.assertEqual(self.rodar(comando, "pt"),
                         "\033[1;96m::\033[0m Olá\n\033[1;32m✔\033[0m Sem tradução\n"
                         "\033[1;33m!\033[0m De a b para %x\n\033[1;96m::\033[0m 100%\nUma\nDuas \\n")

    def test_idioma_invalido_ou_sem_arquivo(self):
        for lingua in ("", "../en", "fr", "es"):
            with self.subTest(lingua):
                self.assertEqual(self.rodar('t "Olá"; t ""', lingua), "Olá")

    def test_perguntar_aceita_s_e_y(self):
        for resposta in ("s", "S", "y", "Y"):
            self.assertEqual(self.rodar('perguntar "Apagar?" && echo sim', entrada=resposta + "\n"), "sim\n")
        self.assertEqual(self.rodar('perguntar "Apagar?" || echo não', entrada="n\n"), "não\n")

    def test_prompt_de_cada_idioma(self):
        # O read só mostra a pergunta num terminal; aqui ele é trocado para capturá-la.
        comando = '_linix_carregar; read() { echo "$2"; return 1; }; perguntar "Apagar?" || true'
        for lingua, pergunta in (("pt", "Apagar? [s/N] "), ("es", "Apagar? [s/N] "), ("en", "Delete? [y/N] ")):
            self.assertEqual(self.rodar(comando, lingua), pergunta + "\n")


class TestFilaTraduzida(test_linix.ComFalsos):
    """A fila de verdade, com comandos falsos: a saída inteira sai no idioma pedido."""

    FALSOS = {**test_linix.ComFalsos.FALSOS, "dpkg-query": "printf installed"}
    SAIDAS = {
        "en": """:: Linix needs administrator permission to continue.

━━ [1/2] install: jogos/controles ━━
:: Valve's Steam already handles controller access; steam-devices is left out.
:: Updating the package list
✔ jogos/controles

━━ [2/2] install: sistema/servicos ━━
✖ This item needs your answers; run it without -s.
✖ sistema/servicos failed

━━ Summary ━━
✔ jogos/controles
✖ sistema/servicos
""",
        "es": """:: Linix necesita permiso de administrador para continuar.

━━ [1/2] instalar: jogos/controles ━━
:: La Steam de Valve ya gestiona el acceso a los mandos; no se instala steam-devices.
:: Actualizando la lista de paquetes
✔ jogos/controles

━━ [2/2] instalar: sistema/servicos ━━
✖ Este elemento necesita tus respuestas; ejecútalo sin -s.
✖ sistema/servicos falló

━━ Resumen ━━
✔ jogos/controles
✖ sistema/servicos
""",
    }

    def test_saida_sem_portugues(self):
        progresso = self.d / "progresso"
        for lingua, esperado in self.SAIDAS.items():
            with self.subTest(lingua):
                progresso.unlink(missing_ok=True)
                r = subprocess.run(["bash", str(RAIZ / "lib/fila.sh"), "instalar", "jogos/controles", "sistema/servicos"],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, timeout=60,
                                   env={**self.env, "LINIX_IDIOMA": lingua, "LINIX_PROGRESSO": str(progresso)})
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertEqual(re.sub(r"\x1b\[[\d;]*m", "", r.stdout), esperado)
                # A interface lê o progresso: as palavras dele não mudam com o idioma.
                self.assertEqual(progresso.read_text().split("\n")[:2],
                                 ["inicio jogos/controles", "ok jogos/controles"])


class TestAtalhoTraduzido(test_linix.ComFalsos):
    """O atalho do Proton roda sem a lib: os avisos são gravados já traduzidos."""

    FALSOS = test_linix.LojaComProton.FALSOS

    def test_aviso_do_atalho(self):
        programa = "drive_c/Program Files/Electronic Arts/EA Desktop/EA Desktop/EALauncher.exe"
        ambiente = {**self.env, "ASSINANTE": test_linix.assinante_novo("Electronic Arts, Inc."), "CRIAR": programa}
        atalho = self.casa / ".local/share/linix/ea-app"
        for lingua, aviso in (("en", "Bottles is not installed. Install Bottles with Linix and open EA app again."),
                              ("es", "Bottles no está instalado. Instala Bottles con Linix y vuelve a abrir EA app.")):
            with self.subTest(lingua):
                r = self.item("instalar", "jogos/ea-app", **{**ambiente, "LINIX_IDIOMA": lingua})
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                r = subprocess.run([str(atalho)], env={**ambiente, "SEM_BOTTLES": "1"}, capture_output=True,
                                   text=True, timeout=30)
                self.assertEqual((r.returncode, r.stderr), (1, aviso + "\n"))


class TestOtimizacaoTraduzida(test_linix.ComFalsos):
    """O otimizador roda como root. Aqui roda uma cópia sem essa trava, com o /etc numa pasta
    temporária e comandos falsos."""

    FALSOS = {
        **{nome: "" for nome in ("apt-get", "zramctl", "sysctl", "gsettings", "dpkg-query")},
        "systemctl": '[ "$1" != list-unit-files ] || exit 1',
        "sudo": 'echo "$*" >> "$REGISTRO"',
        "id": "echo 1000",
    }
    PT = """RAM detectada: N MB

== Perguntas (Enter = não, desliga) ==
Usa IMPRESSORA? [s/N] Usa BLUETOOTH? [s/N] Usa modem 3G/4G/chip? [s/N] Usa login corporativo (AD/LDAP)? [s/N] \
Usa agenda/contatos do GNOME (Evolution)? [s/N] Usa a busca de ARQUIVOS no menu (indexador)? [s/N] \
Quer manter ícones na área de trabalho? [s/N] 
== Pacotes ==
ok

== zram (swap comprimida na RAM) ==

== Kernel / memória ==
ok

== Serviços ==
  mantido: cups
  mantido: cups-browsed
  mantido: bluetooth

== Serviços do usuário ==
  Evolution off
  indexador off

== Visual: escuro roxo, Papirus, Inter, dock flutuante ==
ok

== Pronto! Reinicie o notebook. ==
Para religar algo depois: sudo systemctl enable --now <serviço>  (ex.: bluetooth, cups)
"""

    def otimizar(self, lingua, com_lib=True, caminho=""):
        raiz = self.d / f"raiz-{com_lib}"
        if not raiz.exists():
            raiz.mkdir()
            if com_lib:
                shutil.copytree(RAIZ / "lib", raiz / "lib")
                shutil.copytree(RAIZ / "dados/idiomas", raiz / "dados/idiomas")
            codigo = (RAIZ / "otimizar-ubuntu-geral.sh").read_text(encoding="utf-8")
            trava = next(l for l in codigo.splitlines(True) if l.startswith('[ "$EUID" -eq 0 ]'))
            (raiz / "otimizar.sh").write_text(codigo.replace(trava, "").replace("/etc/", f"{self.d}/etc/"),
                                              encoding="utf-8")
            for pasta in ("default", "sysctl.d"):
                (self.d / "etc" / pasta).mkdir(parents=True, exist_ok=True)
        # O read só mostra a pergunta num terminal: as respostas entram por um pseudoterminal.
        principal, terminal = pty.openpty()
        self.addCleanup(os.close, principal)
        self.addCleanup(os.close, terminal)
        os.write(principal, b"y\ns\nn\nn\nn\nn\nn\n")
        r = subprocess.run(["bash", str(raiz / "otimizar.sh")], stdin=terminal, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, text=True, timeout=30,
                           env={**self.env, "PATH": f"{caminho}{self.d}/bin:/usr/bin:/bin", "SUDO_USER": "teste",
                                "LINIX_IDIOMA": lingua})
        self.assertEqual(r.returncode, 0, r.stdout)
        return re.sub(r"\x1b\[[\d;]*m", "", re.sub(r"RAM(.*?) \d+ MB", r"RAM\1 N MB", r.stdout))

    def test_portugues_como_antes(self):
        for lingua, com_lib in (("pt", True), ("../en", True), ("en", False)):
            with self.subTest(lingua=lingua, com_lib=com_lib):
                self.assertEqual(self.otimizar(lingua, com_lib), self.PT)

    def test_traduzido(self):
        for lingua, trechos in (("en", ("Detected RAM: N MB", "Do you use a PRINTER? [y/N] ", "  kept: cups\n",
                                        "== User services ==", "== Done! Restart the laptop. ==")),
                                ("es", ("RAM detectada: N MB", "¿Usas IMPRESORA? [s/N] ", "  conservado: cups\n",
                                        "== Servicios del usuario ==", "== ¡Listo! Reinicia el portátil. =="))):
            with self.subTest(lingua):
                saida = self.otimizar(lingua)
                for trecho in trechos:
                    self.assertIn(trecho, saida)
                for resto in ("Usa ", "Pacotes", "Serviços", "mantido", "Pronto", "religar"):
                    self.assertNotIn(resto, saida)

    def test_nao_carrega_lib_de_outro_dono(self):
        test_linix.criar_falsos(self.d / "outro", {"stat": 'case "${@: -1}" in *.lib.sh) echo 1001;; *) echo 1000;; esac'})
        self.assertEqual(self.otimizar("en", caminho=f"{self.d}/outro:"), self.PT)

    def test_item_leva_o_idioma_pelo_sudo(self):
        r = self.item("instalar", "sistema/otimizar-notebook", LINIX_IDIOMA="en",
                      XDG_STATE_HOME=str(self.d / "estado"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(f"env LINIX_IDIOMA=en bash {RAIZ}/otimizar-ubuntu-geral.sh\n", self.log())


class TestDeteccao(unittest.TestCase):
    def test_linix_sh_escolhe_o_idioma(self):
        casos = (({}, "pt"), ({"LANG": "C"}, "pt"), ({"LANG": "C.UTF-8"}, "pt"), ({"LANG": "POSIX"}, "pt"),
                 ({"LANG": "pt_BR.UTF-8"}, "pt"), ({"LANG": "es_AR.UTF-8"}, "es"), ({"LANG": "de_DE.UTF-8"}, "en"),
                 ({"LANG": "pt_BR", "LC_MESSAGES": "es_ES"}, "es"), ({"LC_MESSAGES": "es_ES", "LC_ALL": "en_US"}, "en"),
                 ({"LC_ALL": "en_US", "LANGUAGE": "es:en"}, "es"), ({"LANG": "en_US", "LANGUAGE": ""}, "en"),
                 ({"LANG": "en_US", "LINIX_IDIOMA": "es"}, "es"), ({"LANG": "es_ES", "LINIX_IDIOMA": "../x"}, "es"))
        with tempfile.TemporaryDirectory() as d:
            falso = Path(d) / "python3"
            falso.write_text('#!/bin/sh\necho "$LINIX_IDIOMA"\n')
            falso.chmod(0o755)
            for variaveis, esperado in casos:
                with self.subTest(variaveis):
                    r = subprocess.run(["bash", str(RAIZ / "linix.sh"), "ajuda"], capture_output=True, text=True,
                                       timeout=30, env={"PATH": f"{d}:{os.environ['PATH']}", "HOME": d, **variaveis})
                    self.assertEqual(r.stdout, esperado + "\n", r.stderr)


class TestPython(unittest.TestCase):
    def test_campos_e_marcador_errado(self):
        with mock.patch.dict(idioma._TRADUCOES, {"Oi {n}": "Hi {n}", "Tchau {n}": "Bye {nome}", "{x}": "{"}):
            self.assertEqual(idioma.t("Oi {n}", n=1), "Hi 1")
            self.assertEqual(idioma.t("Tchau {n}", n=1), "Tchau 1")
            self.assertEqual(idioma.t("{x}", x=2), "2")
            self.assertEqual(idioma.t("Sem {tradução}"), "Sem {tradução}")
            self.assertEqual(idioma.t("Busca: {texto}", texto="x"), "Busca: x")

    def test_toda_chamada_com_campos_funciona(self):
        """Executa cada t("...", campo=...) de app/ com valores de mentira: um campo em conflito dá TypeError."""
        for arquivo in (RAIZ / "app").glob("*.py"):
            for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
                if (isinstance(no, ast.Call) and getattr(no.func, "id", "") == "t" and no.keywords
                        and isinstance(no.args[0], ast.Constant)):
                    with self.subTest(f"{arquivo.name}:{no.lineno}"):
                        idioma.t(no.args[0].value, **{k.arg: 1 for k in no.keywords})

    def test_arquivo_danificado_fica_em_portugues(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "en").mkdir()
            (Path(d) / "en/interface.tsv").write_bytes(b"Oi\tHi \xe9\n")
            (Path(d) / "en/catalogo.tsv").write_text("Tchau\tBye\n")
            self.assertEqual(idioma.carregar("en", Path(d)), {"Tchau": "Bye"})

    def test_ajuda_sem_home(self):
        ambiente = {k: v for k, v in os.environ.items() if k != "HOME"}
        r = subprocess.run(["bash", "linix.sh", "ajuda"], cwd=RAIZ, env=ambiente, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_catalogo_traduzido(self):
        codigo = """import sys; sys.path.insert(0, "app")
from catalogo import Catalogo
c = Catalogo(); i = c.itens["sistema/atualizar"]
p = next(p for p in c.perfis if p.id == "essencial")
print(i.nome, i.meta["nome"], i.categoria.nome, p.nome, sep="|")
print(i in c.buscar("update everything"), i in c.buscar("atualizar tudo"), i in c.buscar("system"))"""
        for lingua, saida in (("en", "Update everything|Atualizar tudo|System|Essentials\nTrue True True\n"),
                              ("../en", "Atualizar tudo|Atualizar tudo|Sistema|Essencial\nFalse True False\n")):
            r = subprocess.run([sys.executable, "-B", "-c", codigo], cwd=RAIZ, capture_output=True, text=True,
                               timeout=30, env={**os.environ, "LINIX_IDIOMA": lingua})
            self.assertEqual(r.stdout, saida, r.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--faltam"]:
        for nome, chaves in faltando(sys.argv[2]).items():
            print(f"# {nome}.tsv: faltam {len(chaves)}")
            for chave in chaves:
                print(chave.replace("\\", "\\\\").replace("\n", "\\n"))
        print(f"# mensagens de shell com variável dentro do texto: {len(chaves_terminal()[1])}")
        print("\n".join(chaves_terminal()[1]))
    else:
        unittest.main()
