#!/usr/bin/env bash
# nome: Catppuccin
# descricao: Tema em tons pastel
# icone: applications-graphics-symbolic
# palavras: tema janelas pastel
# verificar: test -d "$HOME/.themes/Catppuccin-Dark"

instalar() {
  export BATCH_MODE=true  # sem isto, o instalador para e pergunta se deve aplicar
  tema_do_github Fausto-Korpsvart/Catppuccin-GTK-Theme themes/install.sh -d "$HOME/.themes"
  usar_tema gtk-theme Catppuccin-Light Catppuccin-Dark
}
remover() { largar_tema gtk-theme Catppuccin; rm -rf "$HOME"/.themes/Catppuccin "$HOME"/.themes/Catppuccin-*; }
