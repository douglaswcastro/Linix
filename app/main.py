"""Linha de comando do Linix e porta de entrada da interface gráfica."""
import os
import subprocess
import sys

from catalogo import Catalogo, comando_fila, ler_texto, pendentes, tamanho_legivel
from idioma import t

AJUDA = t("""\
Uso: linix [comando]

  (sem comando)            abre a interface gráfica, ou o menu se não houver tela
  menu                     menu de texto
  listar [categoria]       mostra o catálogo; ● = instalado, × = não serve aqui
                           ◐ = incompleto: instalar completa, remover tira o que sobrou
  buscar TERMO             procura no catálogo
  instalar ITEM...         instala ou executa itens
  remover ITEM...          remove itens
  perfis                   mostra os perfis prontos
  aplicar PERFIL|ARQUIVO   instala o que falta de um perfil ou backup e restaura os
                           ajustes do GNOME que o arquivo tiver, depois de perguntar
  exportar ARQUIVO         faz backup: o que está instalado, a aparência e os ajustes
  ajuda                    mostra esta ajuda

Use -s para responder "sim" às confirmações. Exemplo: linix instalar -s vlc steam""")


def estilo(codigo, texto):
    return f"\033[{codigo}m{texto}\033[0m" if sys.stdout.isatty() else texto


def detectar(catalogo):
    estado = catalogo.detectar_estado()
    catalogo.aplicar_estado(estado, catalogo.detectar_impedimentos(), catalogo.detectar_parciais(estado))


def carregar():
    catalogo = Catalogo()
    detectar(catalogo)
    return catalogo


def mostrar(itens):
    for item in itens:
        marca = (estilo("32", "●") if item.instalado else estilo("33", "◐") if item.parcial
                 else "×" if item.impedimento else "▸" if item.acao else "○")
        print(f"  {marca} {item.id:<34} {item.nome} {estilo('2', '- ' + (item.impedimento or item.descricao))}")


def sim(pergunta):
    try:
        return input(f"{pergunta} {t('[s/N]')} ").strip().lower().startswith(("s", "y"))
    except EOFError:
        return False


def executar(acao, itens, automatico=False):
    fila = pendentes(itens, acao)
    for item in itens:
        if item not in fila:
            motivo = item.impedimento if acao == "instalar" and item.impedimento else (t("já instalado") if acao == "instalar" else
                      t("não instalado") if not (item.instalado or item.parcial) else t("não tem remoção automática"))
            print(t("  {nome}: {motivo}, pulando", nome=item.nome, motivo=motivo))
    if not fila:
        return 0
    if not automatico:
        print(t("\nVai instalar:") if acao == "instalar" else t("\nVai remover:"))
        for item in fila:
            print(f"  • {item.nome}" + (t(" (cerca de {tamanho})", tamanho=tamanho_legivel(item.tamanho)) if item.tamanho else ""))
            if acao == "instalar" and item.confirmar:
                print(estilo("33", f"    {item.confirmar}"))
        if not sim(t("Continuar?")):
            return 1
    ambiente = {**os.environ, "LINIX_SIM": "1" if automatico else "0"}
    try:
        codigo = subprocess.run(comando_fila(acao, fila), env=ambiente).returncode
    except KeyboardInterrupt:
        return 130
    if acao == "instalar" and any(i.reiniciar for i in fila):
        print(t("\nReinicie o computador para aplicar todas as mudanças."))
    elif acao == "instalar" and any(i.sair for i in fila):
        print(t("\nSaia da sessão e entre de novo para aplicar as mudanças."))
    return codigo


def modulo_ajustes():
    """None onde não há PyGObject: aí backup e restauração ficam só com os programas."""
    try:
        import ajustes
    except ImportError:
        return None
    return ajustes


def aplicar_arquivo(catalogo, caminho, automatico):
    """Instala o que o arquivo lista e restaura os ajustes que ele trouxer."""
    ajustes, restaurar = modulo_ajustes(), []
    try:
        texto = ler_texto(caminho)
        itens, desconhecidos = catalogo.interpretar_lista(texto)
    except (OSError, ValueError) as e:
        print(t("Não foi possível ler o perfil: {erro}", erro=e), file=sys.stderr)
        return 2
    if desconhecidos:
        resto = t(" e mais {n}", n=len(desconhecidos) - 10) if len(desconhecidos) > 10 else ""
        print(t("Ignorados (não estão no catálogo):"), ", ".join(desconhecidos[:10]) + resto, file=sys.stderr)
    if ajustes:
        restaurar, ignorados = ajustes.interpretar(texto)
        if ignorados:
            print(t("Ajustes ignorados (inválidos ou que não existem neste computador): {n}", n=ignorados), file=sys.stderr)
    if restaurar and (automatico or sim(t("Restaurar {n} ajuste(s) de aparência e do GNOME?", n=len(restaurar)))):
        try:
            anteriores = ajustes.guardar_anteriores(catalogo)
        except OSError as e:
            print(t("Ajustes não restaurados: não foi possível guardar os atuais ({erro})", erro=e), file=sys.stderr)
            restaurar = []
        else:
            print(t("{n} ajuste(s) restaurados. Para voltar: linix aplicar {arquivo}",
                    n=ajustes.aplicar(restaurar), arquivo=anteriores))
    else:
        restaurar = []
    antes = ajustes.atuais((e, c) for e, c, _ in restaurar) if restaurar else None
    codigo = executar("instalar", itens, automatico)
    if restaurar:  # itens de tema trocam o tema em uso, e alguns ajustes só existem depois de instalar
        ajustes.manter(texto, antes)
    return codigo


def escolher(titulo, opcoes):
    print(f"\n{estilo('1;35', titulo)}")
    for n, texto in enumerate(opcoes, 1):
        print(f"  {n:>2}. {texto}")
    resposta = input(t("Números separados por espaço (Enter volta): ")).replace(",", " ").split()
    return [int(r) - 1 for r in resposta if r.isdecimal() and 0 < int(r) <= len(opcoes)]


def menu():
    catalogo = carregar()
    try:
        while True:
            grupos = [(f"{c.nome} - {c.descricao}", c.itens) for c in catalogo.categorias]
            grupos += [(t("Perfil {nome} - {descricao}", nome=p.nome, descricao=p.descricao), p.itens) for p in catalogo.perfis]
            escolha = escolher("LINIX", [g[0] for g in grupos])
            if not escolha:
                return 0
            titulo, itens = grupos[escolha[0]]
            marcados = escolher(titulo, [f"{'●' if i.instalado else '◐' if i.parcial else ' '} {i.nome} - {i.descricao}" for i in itens])
            if marcados:
                executar("instalar", [itens[n] for n in marcados])
                detectar(catalogo)
    except (EOFError, KeyboardInterrupt):
        print()
        return 0


def main(args):
    automatico = "-s" in args
    args = [a for a in args if a != "-s"]
    comando, resto = (args[0], args[1:]) if args else ("ajuda", [])

    if comando == "gui":
        import gui
        return gui.main()
    if comando == "menu":
        return menu()
    if comando in ("ajuda", "-h", "--help"):
        print(AJUDA)
        return 0

    if comando == "listar":
        catalogo = carregar()
        categorias = [c for c in catalogo.categorias if not resto or c.id in resto]
        if not categorias:
            print(t("Categorias:"), ", ".join(c.id for c in catalogo.categorias), file=sys.stderr)
            return 2
        for categoria in categorias:
            print(estilo("1;35", f"\n{categoria.nome}"))
            mostrar(categoria.itens)
        return 0
    if comando == "buscar" and resto:
        achados = carregar().buscar(" ".join(resto))
        mostrar(achados)
        return 0 if achados else 1
    if comando in ("instalar", "remover") and resto:
        catalogo = carregar()
        itens = [catalogo.achar(r) for r in resto]
        if None in itens:
            faltam = [r for r, i in zip(resto, itens) if i is None]
            print(t("Não encontrado no catálogo:"), ", ".join(faltam), file=sys.stderr)
            return 2
        unicos = list({i.id: i for i in itens}.values())
        return executar(comando, unicos, automatico)
    if comando == "perfis":
        for perfil in Catalogo().perfis:
            print(f"  {perfil.id:<18} {perfil.descricao} " + t("({n} itens)", n=len(perfil.itens)))
        return 0
    if comando == "aplicar" and len(resto) == 1:
        catalogo = carregar()
        perfil = next((p for p in catalogo.perfis if p.id == resto[0]), None)
        if perfil:
            return executar("instalar", perfil.itens, automatico)
        return aplicar_arquivo(catalogo, resto[0], automatico)
    if comando == "exportar" and len(resto) == 1:
        catalogo = carregar()
        instalados = [i for i in catalogo.itens.values() if i.instalado]
        ajustes = modulo_ajustes()
        fora = []
        linhas = ajustes.exportar(fora) if ajustes else []
        try:
            catalogo.salvar_lista(resto[0], instalados, linhas)
        except OSError as e:
            print(t("Não foi possível salvar: {erro}", erro=e), file=sys.stderr)
            return 2
        if fora:
            print(t("Ficaram fora do backup, no todo ou em parte: {n} ajuste(s) ({chaves})",
                    n=len(fora), chaves=", ".join(fora)),
                  file=sys.stderr)
        print(t("{itens} itens e {ajustes} ajustes salvos em {arquivo}",
                itens=len(instalados), ajustes=len(linhas), arquivo=resto[0]))
        return 0

    print(AJUDA, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
