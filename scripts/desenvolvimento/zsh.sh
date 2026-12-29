#!/usr/bin/env bash
# nome: ZSH + Oh My Zsh
# descricao: Shell com sugestões e cores enquanto você digita
# verificar: test -d "$HOME/.oh-my-zsh"
# palavras: terminal shell

instalar() {
  local plugins="$HOME/.oh-my-zsh/custom/plugins" p
  apt_instalar zsh git curl fonts-firacode
  if [ ! -d "$HOME/.oh-my-zsh" ]; then
    baixar https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh "$LINIX_TMP/omz.sh"
    ZSH='' sh "$LINIX_TMP/omz.sh" --unattended --keep-zshrc
  fi
  # Um .zshrc só com a linha que o path_local escreve conta como ausente.
  grep -qsvE '^$|^# Linix: |^case ":\$PATH:"' "$HOME/.zshrc" || cp "$HOME/.oh-my-zsh/templates/zshrc.zsh-template" "$HOME/.zshrc"
  for p in zsh-autosuggestions zsh-syntax-highlighting; do
    [ -d "$plugins/$p" ] || clonar "https://github.com/zsh-users/$p" "$plugins/$p"
  done
  sed -i 's/^plugins=(git)$/plugins=(git zsh-autosuggestions zsh-syntax-highlighting)/' "$HOME/.zshrc"
  path_local # sem isto, o que está em ~/.local/bin some ao trocar o bash pelo zsh
  if [ -d "$HOME/.bun/bin" ]; then path_local .bun/bin; fi
  sudo chsh -s "$(command -v zsh)" "$USER"
  info "Saia da sessão e entre de novo para o ZSH virar o shell padrão."
}
remover() {
  sudo chsh -s /bin/bash "$USER"
  mv "$HOME/.oh-my-zsh" "$HOME/.oh-my-zsh.removido-$(date +%s)"
  if [ -f "$HOME/.zshrc" ]; then mv "$HOME/.zshrc" "$HOME/.zshrc.removido-$(date +%s)"; fi
  info "Shell padrão de volta ao bash; os arquivos antigos foram renomeados, não apagados."
}
