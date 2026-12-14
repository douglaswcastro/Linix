#!/usr/bin/env bash
# nome: Tokyo Night
# descricao: Tema em azul e violeta, inspirado em Tóquio à noite
# icone: weather-clear-night-symbolic
# palavras: tema janelas toquio
# verificar: test -d "$HOME/.themes/Tokyonight-Dark"

instalar() {
  tema_do_github Fausto-Korpsvart/Tokyonight-GTK-Theme themes/install.sh -d "$HOME/.themes"
  usar_tema gtk-theme Tokyonight-Light Tokyonight-Dark
}
remover() { largar_tema gtk-theme Tokyonight; rm -rf "$HOME"/.themes/Tokyonight "$HOME"/.themes/Tokyonight-*; }
