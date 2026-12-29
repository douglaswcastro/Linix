#!/usr/bin/env python3
"""Instala e remove DE VERDADE os itens de uma categoria. Só para máquinas descartáveis.

Uso: LINIX_DESCARTAVEL=1 dev/testar-itens.py categoria [--mudados REF]
Com --mudados, testa só os itens alterados desde REF (todos, se lib/ mudou)."""
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
sys.dont_write_bytecode = True
from catalogo import Catalogo, comando_fila  # noqa: E402

JA_VINHAM = set()
LIMITE = 20 * 60
PULAR = {"multimidia/davinci-resolve": "precisa de um arquivo baixado à mão",
         "jogos/ea-app": "o instalador da EA precisa de tela",
         "jogos/ubisoft-connect": "o instalador da Ubisoft precisa de tela",
         "jogos/battlenet": "o instalador da Blizzard precisa de tela"}


def escolhidos(catalogo, categoria, ref):
    itens = [i for i in catalogo.itens.values() if i.categoria.id == categoria and not i.acao]
    if not ref:
        return itens
    mudou = subprocess.run(["git", "-C", str(RAIZ), "diff", "--name-only", f"{ref}...HEAD"],
                           check=True, capture_output=True, text=True).stdout.split()
    if any(m.startswith("lib/") or m == "dev/testar-itens.py" for m in mudou):
        return itens
    return [i for i in itens if f"scripts/{i.id}.sh" in mudou]


def rodar(acao, item):
    """None se deu certo, ou o motivo da falha."""
    try:
        r = subprocess.run(comando_fila(acao, [item]), stdin=subprocess.DEVNULL, timeout=LIMITE,
                           env={**os.environ, "LINIX_SIM": "1", "TERM": "xterm"})
    except subprocess.TimeoutExpired:
        return f"{acao}: passou de {LIMITE // 60} minutos"
    if r.returncode:
        return f"{acao}: falhou"
    instalado = catalogo.detectar_estado()[item.id]
    # O GitHub já traz alguns programas instalados por fora do apt; esses continuam lá.
    if instalado != (acao == "instalar") and not (acao == "remover" and item.id in JA_VINHAM):
        return f"{acao}: terminou, mas o Linix " + ("ainda o vê instalado" if instalado else "não o reconhece")
    return None


def testar(item):
    if item.id in PULAR:
        return "➖", PULAR[item.id]
    if item.impedimento:
        return "➖", item.impedimento
    ja_vinha = " (já vinha na máquina)" if item.instalado else ""
    motivo = rodar("instalar", item)
    if motivo:
        return "❌", motivo
    if not item.removivel:
        return "✅", "instala; não tem remoção" + ja_vinha
    motivo = rodar("remover", item)
    return ("❌", motivo) if motivo else ("✅", "instala e remove" + ja_vinha)


def limpar():
    """Devolve espaço em disco entre um item e outro."""
    for comando in ("sudo apt-get autoremove -y", "sudo apt-get clean", "sudo flatpak uninstall --system --unused -y"):
        subprocess.run(comando.split(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)


if __name__ == "__main__":
    if os.environ.get("LINIX_DESCARTAVEL") != "1":
        sys.exit("Isto instala e REMOVE programas de verdade. Só rode numa máquina descartável, com LINIX_DESCARTAVEL=1.")
    argumentos = sys.argv[1:]
    referencia = argumentos[2] if argumentos[1:2] == ["--mudados"] else None
    catalogo = Catalogo()
    itens = escolhidos(catalogo, argumentos[0], referencia)
    if itens:
        catalogo.aplicar_estado(catalogo.detectar_estado(), catalogo.detectar_impedimentos())
        JA_VINHAM.update(i.id for i in itens if i.instalado)
        if subprocess.run(["sudo", "modprobe", "-n", "zram"], stderr=subprocess.DEVNULL).returncode:
            PULAR["sistema/zram"] = "o kernel desta máquina de teste não tem zram"
    linhas, falhou = ["| | Item | Resultado | Tempo |", "|---|---|---|---|"], False
    for item in itens:
        print(f"::group::{item.id}", flush=True)
        inicio = time.monotonic()
        marca, texto = testar(item)
        limpar()
        print("::endgroup::")
        print(f"{marca} {item.id}: {texto}", flush=True)
        falhou |= marca == "❌"
        linhas.append(f"| {marca} | `{item.id}` | {texto} | {time.monotonic() - inicio:.0f} s |")
    if itens and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(linhas) + "\n")
    sys.exit(falhou)
