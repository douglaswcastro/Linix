#!/usr/bin/env bash
# Calcula a versão da próxima release a partir dos commits desde a última tag vX.Y.Z.
#   "tipo!:" ou BREAKING CHANGE -> 3.0.0    "feat:" -> 2.1.0    qualquer outro -> 2.0.1
# Se o arquivo VERSAO tiver um número maior que a última tag, ele vence.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
arquivo="$(cat VERSAO)"
tag="$(git tag --list 'v[0-9]*.[0-9]*.[0-9]*' --merged HEAD --sort=-v:refname | sed -n 1p)"
[ -n "$tag" ] || { echo "$arquivo"; exit; }
atual="${tag#v}"
if [ "$arquivo" != "$atual" ] && [ "$(printf '%s\n' "$arquivo" "$atual" | sort -V | tail -n 1)" = "$arquivo" ]; then
  echo "$arquivo"; exit
fi
IFS=. read -r maior menor correcao <<< "$atual"
mensagens="$(git log --format=%B "$tag..HEAD")"
if grep -E '^[a-z]+(\([^)]*\))?!:|^BREAKING CHANGE' <<< "$mensagens" >/dev/null; then
  echo "$((maior + 1)).0.0"
elif grep -E '^feat(\([^)]*\))?:' <<< "$mensagens" >/dev/null; then
  echo "$maior.$((menor + 1)).0"
else
  echo "$maior.$menor.$((correcao + 1))"
fi
