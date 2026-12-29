#!/usr/bin/env bash
# nome: Instalar arquivo .deb
# descricao: Escolha um .deb do computador e instale com as dependências
# icone: package-x-generic-symbolic
# acao: sim

instalar() {
  local arquivo
  if command -v zenity >/dev/null && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    arquivo="$(zenity --file-selection --title="$(t "Escolha o arquivo .deb")" --file-filter='*.deb' 2>/dev/null)" || falhar "Nenhum arquivo escolhido."
  else
    read -erp "$(t "Caminho do arquivo .deb:") " arquivo
  fi
  [ -f "$arquivo" ] || falhar "Arquivo não encontrado: %s" "$arquivo"
  apt_instalar "$(realpath "$arquivo")"
}
