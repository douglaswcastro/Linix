#!/usr/bin/env bash
# nome: Fluent
# descricao: Tema claro e escuro no estilo do Windows 11
# icone: applications-graphics-symbolic
# palavras: tema janelas windows microsoft
# verificar: test -d "$HOME/.themes/Fluent-Dark"

instalar() {
  tema_do_github vinceliuice/Fluent-gtk-theme install.sh -d "$HOME/.themes" -s standard
  usar_tema gtk-theme Fluent-Light Fluent-Dark
}
remover() { largar_tema gtk-theme Fluent; rm -rf "$HOME"/.themes/Fluent "$HOME"/.themes/Fluent-*; }
