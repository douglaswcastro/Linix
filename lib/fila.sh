#!/usr/bin/env bash
# Executa uma fila de scripts, continua se um falhar e mostra um resumo.
# Uso interno: fila.sh instalar|remover categoria/id [...]
# Se LINIX_PROGRESSO apontar para um arquivo, registra "inicio|ok|erro <id>" nele.
set -u
LINIX_RAIZ="$(dirname "$(dirname "$(readlink -f "$0")")")"; export LINIX_RAIZ
. "$LINIX_RAIZ/lib/linix.lib.sh"
ACAO="$1"; shift
case "$ACAO" in instalar|remover) ;; *) falhar "Ação inválida: %s" "$ACAO" ;; esac

LINIX_TMP="$(mktemp -d)"; export LINIX_TMP
MANTER=""
limpar() {
  if [ -n "$MANTER" ]; then pkill -P "$MANTER" 2>/dev/null; kill "$MANTER" 2>/dev/null; fi
  rm -rf "$LINIX_TMP"
}
trap limpar EXIT
CANCELADO=0
trap 'CANCELADO=1' INT

registrar() { if [ -n "${LINIX_PROGRESSO:-}" ]; then echo "$*" >> "$LINIX_PROGRESSO"; fi; }

info "O Linix precisa de permissão de administrador para continuar."
sudo -v || falhar "Sem permissão de administrador; nada foi alterado."
# Mantém a autorização viva em instalações demoradas.
# Sem herdar a saída, para não segurar o terminal depois do fim.
( while sleep 50; do sudo -n -v || exit; done ) >/dev/null 2>&1 </dev/null & MANTER=$!

CERTO=(); FALHA=(); N=0; TOTAL=$#
# Só para mostrar: os argumentos e o arquivo de progresso continuam em português.
if [ "$ACAO" = instalar ]; then VERBO="$(t "instalar")"; else VERBO="$(t "remover")"; fi
for id in "$@"; do
  [ $CANCELADO = 1 ] && break
  N=$((N + 1))
  printf '\n\e[1;35m━━ [%d/%d] %s: %s ━━\e[0m\n' "$N" "$TOTAL" "$VERBO" "$id"
  registrar inicio "$id"
  if bash "$LINIX_RAIZ/lib/item.sh" "$ACAO" "$LINIX_RAIZ/scripts/$id.sh"; then
    CERTO+=("$id"); registrar ok "$id"; ok "$id"
  else
    FALHA+=("$id"); registrar erro "$id"; erro "%s falhou" "$id"
  fi
done

printf '\n\e[1;35m━━ %s ━━\e[0m\n' "$(t "Resumo")"
for id in "${CERTO[@]}"; do ok "$id"; done
for id in "${FALHA[@]}"; do erro "$id"; done
[ $CANCELADO = 1 ] && { aviso "Cancelado."; exit 130; }
[ ${#FALHA[@]} -eq 0 ]
