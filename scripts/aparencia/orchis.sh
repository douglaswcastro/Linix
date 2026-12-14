#!/usr/bin/env bash
# nome: Orchis
# descricao: Tema claro e escuro inspirado no Material Design
# icone: applications-graphics-symbolic
# palavras: tema janelas material google
# verificar: test -d "$HOME/.themes/Orchis-Dark"

instalar() {
  tema_do_github vinceliuice/Orchis-theme install.sh -d "$HOME/.themes" -s standard
  usar_tema gtk-theme Orchis-Light Orchis-Dark
}
remover() { largar_tema gtk-theme Orchis; rm -rf "$HOME"/.themes/Orchis "$HOME"/.themes/Orchis-*; }
