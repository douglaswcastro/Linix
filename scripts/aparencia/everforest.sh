#!/usr/bin/env bash
# nome: Everforest
# descricao: Tema em verde suave, confortável para os olhos
# icone: applications-graphics-symbolic
# palavras: tema janelas verde floresta
# verificar: test -d "$HOME/.themes/Everforest-Dark"

instalar() {
  tema_do_github Fausto-Korpsvart/Everforest-GTK-Theme themes/install.sh -d "$HOME/.themes"
  usar_tema gtk-theme Everforest-Light Everforest-Dark
}
remover() { largar_tema gtk-theme Everforest; rm -rf "$HOME"/.themes/Everforest "$HOME"/.themes/Everforest-*; }
