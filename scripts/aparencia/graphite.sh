#!/usr/bin/env bash
# nome: Graphite
# descricao: Tema em tons de cinza, claro e escuro
# icone: applications-graphics-symbolic
# palavras: tema janelas cinza
# verificar: test -d "$HOME/.themes/Graphite-Dark"

instalar() {
  tema_do_github vinceliuice/Graphite-gtk-theme install.sh -d "$HOME/.themes"
  usar_tema gtk-theme Graphite-Light Graphite-Dark
}
remover() { largar_tema gtk-theme Graphite; rm -rf "$HOME"/.themes/Graphite "$HOME"/.themes/Graphite-*; }
