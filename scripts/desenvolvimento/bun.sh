#!/usr/bin/env bash
# nome: Bun
# descricao: Executa JavaScript e TypeScript e gerencia pacotes
# verificar: test -x "$HOME/.bun/bin/bun" || command -v bun
# palavras: javascript typescript node

instalar() {
  if [ ! -x "$HOME/.bun/bin/bun" ] && ! command -v bun >/dev/null; then
    apt_instalar curl unzip
    baixar https://bun.sh/install "$LINIX_TMP/bun.sh"
    # Com a pasta já no PATH, o instalador não a acrescenta ao .bashrc ou ao .zshrc: o path_local faz isso nos dois.
    BUN_INSTALL="$HOME/.bun" PATH="$HOME/.bun/bin:$PATH" bash "$LINIX_TMP/bun.sh"
  fi
  # A pasta inteira, e não um atalho: é nela que ficam os programas do "bun add -g".
  if [ -x "$HOME/.bun/bin/bun" ]; then path_local .bun/bin; fi
  info "Abra um terminal novo e digite bun."
}
remover() {
  if [ -e "$HOME/.bun/bin/bun" ]; then
    rm -f "$HOME/.bun/bin/bun" "$HOME/.bun/bin/bunx"
  elif command -v bun >/dev/null; then
    aviso "O comando bun não veio do instalador oficial. Remova-o pela ferramenta que o instalou."
  fi
  info "Pacotes globais, cache e configurações continuam em ~/.bun."
}
