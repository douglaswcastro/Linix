"""Linha de comando do Linix e porta de entrada da interface gráfica."""
import os
import subprocess
import sys

from catalogo import Catalogo, comando_fila, pendentes, tamanho_legivel

AJUDA = """\
Uso: linix [comando]

  (sem comando)            abre a interface gráfica, ou o menu se não houver tela
  menu                     menu de texto
  listar [categoria]       mostra o catálogo; ● = instalado, × = não serve aqui
                           ◐ = incompleto: instalar completa, remover tira o que sobrou
  buscar TERMO             procura no catálogo
  instalar ITEM...         instala ou executa itens
  remover ITEM...          remove itens
  perfis                   mostra os perfis prontos
  aplicar PERFIL|ARQUIVO   instala o que falta de um perfil
  exportar ARQUIVO         salva o que está instalado como perfil
  ajuda                    mostra esta ajuda

Use -s para responder "sim" às confirmações. Exemplo: linix instalar -s vlc steam"""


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
        return input(f"{pergunta} [s/N] ").strip().lower().startswith("s")
    except EOFError:
        return False


def executar(acao, itens, automatico=False):
    fila = pendentes(itens, acao)
    for item in itens:
        if item not in fila:
            motivo = item.impedimento if acao == "instalar" and item.impedimento else ("já instalado" if acao == "instalar" else
                      "não instalado" if not (item.instalado or item.parcial) else "não tem remoção automática")
            print(f"  {item.nome}: {motivo}, pulando")
    if not fila:
        return 0
    if not automatico:
        print(f"\nVai {acao}:")
        for item in fila:
            print(f"  • {item.nome}" + (f" (cerca de {tamanho_legivel(item.tamanho)})" if item.tamanho else ""))
            if acao == "instalar" and item.confirmar:
                print(estilo("33", f"    {item.confirmar}"))
        if not sim("Continuar?"):
            return 1
    ambiente = {**os.environ, "LINIX_SIM": "1" if automatico else "0"}
    try:
        codigo = subprocess.run(comando_fila(acao, fila), env=ambiente).returncode
    except KeyboardInterrupt:
        return 130
    if acao == "instalar" and any(i.reiniciar for i in fila):
        print("\nReinicie o computador para aplicar todas as mudanças.")
    elif acao == "instalar" and any(i.sair for i in fila):
        print("\nSaia da sessão e entre de novo para aplicar as mudanças.")
    return codigo


def escolher(titulo, opcoes):
    print(f"\n{estilo('1;35', titulo)}")
    for n, texto in enumerate(opcoes, 1):
        print(f"  {n:>2}. {texto}")
    resposta = input("Números separados por espaço (Enter volta): ").replace(",", " ").split()
    return [int(r) - 1 for r in resposta if r.isdecimal() and 0 < int(r) <= len(opcoes)]


def menu():
    catalogo = carregar()
    try:
        while True:
            grupos = [(f"{c.nome} - {c.descricao}", c.itens) for c in catalogo.categorias]
            grupos += [(f"Perfil {p.nome} - {p.descricao}", p.itens) for p in catalogo.perfis]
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
            print("Categorias:", ", ".join(c.id for c in catalogo.categorias), file=sys.stderr)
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
            print("Não encontrado no catálogo:", ", ".join(faltam), file=sys.stderr)
            return 2
        unicos = list({i.id: i for i in itens}.values())
        return executar(comando, unicos, automatico)
    if comando == "perfis":
        for perfil in Catalogo().perfis:
            print(f"  {perfil.id:<18} {perfil.descricao} ({len(perfil.itens)} itens)")
        return 0
    if comando == "aplicar" and len(resto) == 1:
        catalogo = carregar()
        itens = next((p.itens for p in catalogo.perfis if p.id == resto[0]), None)
        if itens is None:
            try:
                itens, desconhecidos = catalogo.ler_lista(resto[0])
            except (OSError, UnicodeDecodeError) as e:
                print(f"Não foi possível ler o perfil: {e}", file=sys.stderr)
                return 2
            if desconhecidos:
                print("Ignorados (não estão no catálogo):", ", ".join(desconhecidos), file=sys.stderr)
        return executar("instalar", itens, automatico)
    if comando == "exportar" and len(resto) == 1:
        catalogo = carregar()
        instalados = [i for i in catalogo.itens.values() if i.instalado]
        catalogo.salvar_lista(resto[0], instalados)
        print(f"{len(instalados)} itens salvos em {resto[0]}")
        return 0

    print(AJUDA, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
