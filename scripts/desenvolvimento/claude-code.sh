#!/usr/bin/env bash
# nome: Claude Code + Claude Desktop
# descricao: Assistente da Anthropic no terminal e no aplicativo para computador
# verificar: { test -x "$HOME/.local/bin/claude" || command -v claude; } && apt_instalado claude-desktop
# parcial: test -e "$HOME/.local/bin/claude" || test -L "$HOME/.local/bin/claude" || apt_instalado claude-desktop
# palavras: ia ai cli

# O aplicativo não traz o comando "claude": são duas instalações.
instalar() {
  # O comando fica na pasta do usuário, sem sudo, e se atualiza sozinho.
  if [ ! -x "$HOME/.local/bin/claude" ] && ! command -v claude >/dev/null; then
    baixar https://claude.ai/install.sh "$LINIX_TMP/claude.sh"
    bash "$LINIX_TMP/claude.sh"
  fi
  path_local

  # O pacote também cadastra o repositório. Um segundo cadastro, com outra chave, faria o apt parar.
  apt_atualizar
  if ! apt_existe claude-desktop; then
    repo_apt claude-desktop https://downloads.claude.ai/claude-desktop/key.asc \
      "deb [arch=amd64,arm64 signed-by=@CHAVE@] https://downloads.claude.ai/claude-desktop/apt/stable stable main"
  fi
  apt_instalar claude-desktop
  info "No terminal: abra uma janela nova e digite claude. No menu de aplicativos: procure por Claude."
}
remover() {
  if apt_instalado claude-desktop; then apt_remover claude-desktop; repo_apt_remover claude-desktop; fi
  if [ -e "$HOME/.local/bin/claude" ] || [ -L "$HOME/.local/bin/claude" ]; then
    rm -f "$HOME/.local/bin/claude"
    rm -rf "$HOME/.local/share/claude"
  elif command -v claude >/dev/null; then
    aviso "O comando claude não veio do instalador oficial. Remova-o pela ferramenta que o instalou."
  fi
  info "Suas configurações continuam em ~/.claude e ~/.config/Claude."
}
