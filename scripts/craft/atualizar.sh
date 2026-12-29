#!/usr/bin/env bash
# nome: Atualizar os Craft Apps
# descricao: Traz para a última versão os que já estão instalados
# icone: software-update-available-symbolic
# acao: sim
# destaque: sim

# Estes apps não têm repositório APT: a versão nova vem das releases do GitHub.
# O "Atualizar tudo" (sistema/atualizar) também chama este script.
instalar() {
  local script alvo repo pacote nova atual falhas=0
  for script in "$LINIX_RAIZ"/scripts/*/*.sh; do
    alvo="$(LINIX_SCRIPT="$script" meta github)"
    [ -n "$alvo" ] || continue
    repo="${alvo% *}"; pacote="${alvo#* }"
    apt_instalado "$pacote" || continue
    # Em subprocesso: a falha de um não impede os outros.
    nova="$(github_localizar "$repo" && sed -E 's/.*-([0-9][^-]*)-linux-.*/\1/' <<< "$GH_ARQUIVO")" || { falhas=1; continue; }
    atual="$(dpkg-query -W -f='${Version}' "$pacote")"
    if dpkg --compare-versions "${atual%-*}" ge "$nova"; then
      ok "%s %s já é a última versão" "$pacote" "$nova"
    else
      info "$pacote: ${atual%-*} → $nova"
      bash "$LINIX_RAIZ/lib/item.sh" instalar "$script" || { erro "%s falhou" "$pacote"; falhas=1; }
    fi
  done
  [ $falhas = 0 ]
}
