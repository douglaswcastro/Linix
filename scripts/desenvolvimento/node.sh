#!/usr/bin/env bash
# nome: Node.js LTS
# descricao: Node e npm do repositório NodeSource
# verificar: command -v node
# palavras: javascript npm

instalar() {
  baixar https://deb.nodesource.com/setup_lts.x "$LINIX_TMP/nodesource.sh"
  sudo -E bash "$LINIX_TMP/nodesource.sh"
  apt_instalar nodejs
}
remover() {
  apt_instalado nodejs || falhar "Este Node não veio do APT (nvm, fnm...?). Remova-o pela ferramenta que o instalou."
  apt_remover nodejs
  sudo rm -f /etc/apt/sources.list.d/nodesource.list /etc/apt/sources.list.d/nodesource.sources
}
