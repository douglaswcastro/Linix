#!/usr/bin/env bash
# Executa UM script do catálogo. Uso interno: item.sh instalar|remover caminho.sh
# Roda em processo próprio para que "set -e" valha de verdade dentro das funções.
set -eo pipefail
export LINIX_SCRIPT="$2"
# shellcheck source=linix.lib.sh
. "$LINIX_RAIZ/lib/linix.lib.sh"
# shellcheck disable=SC1090
. "$LINIX_SCRIPT"
cd "$LINIX_TMP"
"$1"
