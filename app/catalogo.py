"""Lê o catálogo (scripts/<categoria>/<id>.sh) e descobre o que está instalado."""
import json
import os
import re
import shutil
import subprocess
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from idioma import IDIOMA, t

RAIZ = Path(__file__).resolve().parent.parent
FILA = RAIZ / "lib" / "fila.sh"
EXTENSOES = Path.home() / ".local/share/gnome-shell/extensions"

CHAVES = {"nome", "descricao", "icone", "apt", "flatpak", "snap", "github", "verificar",
          "confirmar", "reiniciar", "acao", "remover", "palavras", "destaque", "requer", "requer_aviso", "extensao",
          "parcial"}
MAXIMO_ARQUIVO = 1024 * 1024  # perfil ou backup, que podem vir de qualquer lugar


def normalizar(texto):
    """Minúsculas e sem acento, para a busca."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def ler_cabecalho(caminho):
    """Pares "# chave: valor" do topo do arquivo, até a primeira linha sem #."""
    meta = {}
    for linha in Path(caminho).read_text(encoding="utf-8").splitlines():
        if not linha.startswith("#"):
            break
        achado = re.match(r"#\s*(\w+):\s*(.*)", linha)
        if achado:
            meta.setdefault(achado[1], achado[2].strip())
    return meta


def ler_texto(caminho):
    """Conteúdo de um perfil ou backup. Lê uma vez só: o caminho pode ser um pipe."""
    with open(caminho, "rb") as arquivo:
        dados = arquivo.read(MAXIMO_ARQUIVO + 1)
    if len(dados) > MAXIMO_ARQUIVO:
        raise ValueError(t("o arquivo tem mais de 1 MB"))
    return dados.decode("utf-8")


def gravar_texto(caminho, texto):
    """Troca o arquivo de uma vez, para uma falha não deixá-lo pela metade. Mantém links e permissões."""
    destino = Path(os.path.realpath(caminho))
    if Path(caminho).exists() and not Path(caminho).is_file():  # pipe ou /dev/stdout não se substituem
        Path(caminho).write_text(texto, encoding="utf-8")
        return
    temporario = destino.with_name(f".linix-{uuid.uuid4().hex}.tmp")
    try:
        with open(temporario, "x", encoding="utf-8") as arquivo:
            if destino.exists():
                os.chmod(temporario, destino.stat().st_mode & 0o7777)
            arquivo.write(texto)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, destino)
    finally:
        temporario.unlink(missing_ok=True)


@dataclass
class Categoria:
    id: str
    nome: str
    descricao: str
    icone: str
    cor: str
    ordem: int
    itens: list = field(default_factory=list)
    nome_original: str = ""   # em português, para a busca


@dataclass
class Item:
    id: str
    categoria: Categoria
    meta: dict
    removivel: bool
    tamanho: int = 0          # MB aproximados em disco; 0 = desconhecido
    instalado: bool = False
    parcial: bool = False     # não está completo, mas sobrou algo que dá para remover
    impedimento: str = ""     # por que não serve para esta máquina

    @property
    def nome(self):
        return t(self.meta["nome"])

    @property
    def descricao(self):
        return t(self.meta["descricao"])

    @property
    def acao(self):
        """Ação avulsa (atualizar, limpar): executa, mas nunca fica "instalada"."""
        return self.meta.get("acao") == "sim"

    @property
    def destaque(self):
        return self.meta.get("destaque") == "sim"

    @property
    def reiniciar(self):
        return self.meta.get("reiniciar") == "sim"

    @property
    def sair(self):
        """Só vale depois de sair da sessão e entrar de novo."""
        return self.meta.get("reiniciar") == "sessao" or "extensao" in self.meta

    @property
    def confirmar(self):
        return t(self.meta.get("confirmar", ""))

    @property
    def icone_simbolico(self):
        """Símbolo do tema, para ajustes que não são um programa."""
        nome = self.meta.get("icone", "")
        return nome if nome.endswith("-symbolic") else ""

    @property
    def nome_icone(self):
        return "linix-" + self.id.replace("/", "-")

    @property
    def icone_proprio(self):
        """Arquivo em dados/icones/, usado quando o programa não está instalado."""
        pasta = RAIZ / "dados"
        achados = [*pasta.glob(f"icones/{self.nome_icone}.*"), *pasta.glob(f"{self.meta.get('icone') or '-'}.svg")]
        return achados[0] if achados else None

    @property
    def origem(self):
        if "extensao" in self.meta:
            return ""  # a categoria já diz
        for chave, rotulo in (("flatpak", "Flatpak"), ("snap", "Snap"), ("apt", "APT"), ("github", "GitHub")):
            if chave in self.meta:
                return rotulo
        return ""

    def combina(self, consulta):
        # O texto mostrado e o original em português.
        alvo = normalizar(" ".join((self.nome, self.descricao, self.meta["nome"], self.meta["descricao"], self.id,
                                    self.categoria.nome, self.categoria.nome_original, self.meta.get("palavras", ""))))
        return all(termo in alvo for termo in normalizar(consulta).split())


@dataclass
class Perfil:
    id: str
    nome: str
    descricao: str
    itens: list


class Catalogo:
    def __init__(self, raiz=RAIZ):
        self.raiz = Path(raiz)
        self.categorias = []
        self.itens = {}
        tamanhos = self.raiz / "dados" / "tamanhos.json"
        self.tamanhos = json.loads(tamanhos.read_text()) if tamanhos.exists() else {}
        for conf in (self.raiz / "scripts").glob("*/categoria.conf"):
            dados = dict(l.split(": ", 1) for l in conf.read_text(encoding="utf-8").splitlines() if ": " in l)
            categoria = Categoria(conf.parent.name, t(dados["nome"]), t(dados["descricao"]),
                                  dados["icone"], dados["cor"], int(dados["ordem"]), nome_original=dados["nome"])
            for script in conf.parent.glob("*.sh"):
                item = self._ler_item(script, categoria)
                categoria.itens.append(item)
                self.itens[item.id] = item
            categoria.itens.sort(key=lambda i: (not i.destaque, normalizar(i.nome)))
            self.categorias.append(categoria)
        self.categorias.sort(key=lambda c: c.ordem)
        self.perfis = [self._ler_perfil(p) for p in sorted((self.raiz / "perfis").glob("*.txt"))]

    def _ler_item(self, script, categoria):
        meta = ler_cabecalho(script)
        faltam = {"nome", "descricao"} - meta.keys()
        if faltam:
            raise ValueError(f"{script}: falta no cabeçalho: {', '.join(sorted(faltam))}")
        declarativo = bool({"apt", "flatpak", "snap", "github", "extensao"} & meta.keys())
        tem_funcao = re.search(r"^remover\(\)", script.read_text(encoding="utf-8"), re.M)
        removivel = meta.get("remover") != "nao" and bool(declarativo or tem_funcao)
        ident = f"{categoria.id}/{script.stem}"
        return Item(ident, categoria, meta, removivel, self.tamanhos.get(ident, 0))

    def _ler_perfil(self, caminho):
        meta = ler_cabecalho(caminho)
        itens, _ = self.ler_lista(caminho)
        return Perfil(caminho.stem, t(meta.get("nome", caminho.stem)), t(meta.get("descricao", "")), itens)

    def ler_lista(self, caminho):
        return self.interpretar_lista(ler_texto(caminho))

    def interpretar_lista(self, texto):
        """Lê um perfil (um id por linha). Devolve (itens, ids desconhecidos)."""
        itens, desconhecidos = [], []
        for linha in texto.splitlines():
            ident = linha.split("#", 1)[0].strip()
            if not ident:
                continue
            if ident in self.itens:
                itens.append(self.itens[ident])
            else:
                # O arquivo pode vir de fora e o id vai para a tela.
                desconhecidos.append("".join(c for c in ident if c.isprintable())[:80])
        return itens, desconhecidos

    def salvar_lista(self, caminho, itens, ajustes=()):
        """ajustes: linhas "#@" de ajustes.exportar(); para a leitura de itens, são comentários."""
        texto = f"# nome: {t('Meu perfil')}\n# {t('Aplique com: linix aplicar ARQUIVO')}\n"
        gravar_texto(caminho, texto + "".join(f"{linha}\n" for linha in (*(i.id for i in itens), *ajustes)))

    def achar(self, ident):
        """Aceita "categoria/id" ou só "id", se não for ambíguo."""
        if ident in self.itens:
            return self.itens[ident]
        iguais = [i for i in self.itens.values() if i.id.split("/")[1] == ident]
        return iguais[0] if len(iguais) == 1 else None

    def buscar(self, consulta):
        return [i for c in self.categorias for i in c.itens if i.combina(consulta)]

    def detectar_estado(self):
        """Consulta APT, Flatpak e Snap uma vez cada. Devolve {id: instalado}."""
        apt = {l.split()[1] for l in _linhas("dpkg-query", "-W", "-f=${db:Status-Status} ${Package}\n")
               if l.startswith("installed ")}
        flatpak = set(_linhas("flatpak", "list", "--app", "--columns=application"))
        snap = {l.split()[0] for l in _linhas("snap", "list")[1:] if l.split()}
        estado = {}
        testes = {i.id: i.meta["verificar"] for i in self.itens.values() if "verificar" in i.meta and not i.acao}
        with ThreadPoolExecutor(8) as grupo:
            verificados = dict(zip(testes, grupo.map(_verificar, testes.values())))
        for item in self.itens.values():
            meta = item.meta
            if item.acao:
                estado[item.id] = False
            elif "extensao" in meta:
                estado[item.id] = (EXTENSOES / meta["extensao"]).is_dir()
            elif "verificar" in meta:
                estado[item.id] = verificados[item.id]
            else:
                estado[item.id] = (
                    all(p in apt for p in meta.get("apt", "").split())
                    and all(p in flatpak for p in meta.get("flatpak", "").split())
                    and ("github" not in meta or meta["github"].split()[1] in apt)
                    and ("snap" not in meta or meta["snap"].split()[0] in snap))
        return estado

    def detectar_impedimentos(self):
        """{id: motivo} dos itens que não servem para este computador."""
        motivos = {}
        for item in self.itens.values():
            if "requer" in item.meta and not _verificar(item.meta["requer"]):
                aviso = item.meta.get("requer_aviso")
                motivos[item.id] = t(aviso) if aviso else t("Não serve para este computador")
            elif "extensao" in item.meta and not shutil.which("gnome-extensions"):
                motivos[item.id] = t("Só funciona no GNOME")
        pacotes = {p for i in self.itens.values() for p in i.meta.get("apt", "").split()}
        disponiveis, atual = set(), None
        for linha in _linhas("apt-cache", "policy", *sorted(pacotes)):
            if linha.endswith(":") and " " not in linha:
                atual = linha[:-1]
            elif linha.startswith("Candidate:") and "(none)" not in linha:
                disponiveis.add(atual)
        # Logo após formatar, a lista de pacotes pode estar vazia: aí não dá para concluir nada.
        if len(disponiveis) > len(pacotes) / 2:
            for item in self.itens.values():
                if set(item.meta.get("apt", "").split()) - disponiveis:
                    motivos.setdefault(item.id, t("Não disponível para esta versão do Ubuntu"))
        return motivos

    def detectar_parciais(self, estado):
        """Ids dos itens incompletos, entre os que declaram "parcial" no cabeçalho."""
        testes = {i.id: i.meta["parcial"] for i in self.itens.values() if "parcial" in i.meta and not estado.get(i.id)}
        return {ident for ident, teste in testes.items() if _verificar(teste)}

    def aplicar_estado(self, estado, impedimentos=None, parciais=()):
        for ident, instalado in estado.items():
            self.itens[ident].instalado = instalado
        for item in self.itens.values():
            item.parcial = item.id in parciais and not item.instalado
            item.impedimento = "" if item.instalado else (impedimentos or {}).get(item.id, "")


def _linhas(*comando):
    try:
        saida = subprocess.run(comando, capture_output=True, text=True, timeout=30,
                               env={**os.environ, "LC_ALL": "C.UTF-8"})
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [l.strip() for l in saida.stdout.splitlines()]


def _verificar(teste):
    roteiro = f'. "{RAIZ}/lib/linix.lib.sh"\n{teste}'
    try:
        return subprocess.run(["bash", "-c", roteiro], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                              timeout=15).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def pendentes(itens, acao):
    """Tira da fila o que já está no estado pedido ou não serve, preservando a ordem."""
    if acao == "instalar":
        return [i for i in itens if not i.instalado and not i.impedimento]
    return [i for i in itens if (i.instalado or i.parcial) and i.removivel]


def contagem(itens):
    """(instalados, total) do que dá para ter neste computador: sem ações avulsas nem itens indisponíveis."""
    possiveis = [i for i in itens if not i.acao and not i.impedimento]
    return sum(i.instalado for i in possiveis), len(possiveis)


def comando_fila(acao, itens):
    return ["bash", str(FILA), acao, *(i.id for i in itens)]


def numero(valor, casas):
    """Número com o separador decimal do idioma: ponto em inglês, vírgula nos outros."""
    texto = f"{valor:.{casas}f}"
    return texto if IDIOMA == "en" else texto.replace(".", ",")


def tamanho_legivel(mb):
    return f"{numero(mb / 1024, 1)} GB" if mb >= 1024 else f"{mb} MB"
