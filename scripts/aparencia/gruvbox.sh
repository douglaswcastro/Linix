#!/usr/bin/env bash
# nome: Gruvbox
# descricao: Tema de cores quentes e ar retrô
# icone: applications-graphics-symbolic
# palavras: tema janelas retro
# verificar: test -d "$HOME/.themes/Gruvbox-Dark"

instalar() {
  tema_do_github Fausto-Korpsvart/Gruvbox-GTK-Theme themes/install.sh -d "$HOME/.themes"
  usar_tema gtk-theme Gruvbox-Light Gruvbox-Dark
}
remover() { largar_tema gtk-theme Gruvbox; rm -rf "$HOME"/.themes/Gruvbox "$HOME"/.themes/Gruvbox-*; }
