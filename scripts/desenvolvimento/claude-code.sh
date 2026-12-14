#!/usr/bin/env bash
# nome: Claude Code
# descricao: Assistente de programação da Anthropic no terminal
# verificar: test -x "$HOME/.local/bin/claude" || command -v claude
# palavras: ia ai

# O instalador oficial grava tudo na pasta do usuário, sem sudo.
instalar() {
  baixar https://claude.ai/install.sh "$LINIX_TMP/claude.sh"
  bash "$LINIX_TMP/claude.sh"
  info "Abra um terminal novo e digite: claude"
}
remover() {
  [ -e "$HOME/.local/bin/claude" ] || falhar "Este Claude Code não veio do instalador oficial. Remova-o pela ferramenta que o instalou."
  rm -f "$HOME/.local/bin/claude"
  rm -rf "$HOME/.local/share/claude"
  info "Suas configurações continuam em ~/.claude."
}
