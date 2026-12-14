#!/usr/bin/env bash
# nome: Dracula
# descricao: Tema escuro com roxo e rosa
# icone: weather-clear-night-symbolic
# verificar: test -d "$HOME/.themes/Dracula"

instalar() {
  apt_instalar git
  mkdir -p "$HOME/.themes"
  [ -d "$HOME/.themes/Dracula" ] || clonar https://github.com/dracula/gtk "$HOME/.themes/Dracula"
  gset org.gnome.desktop.interface color-scheme prefer-dark
  gset org.gnome.desktop.interface gtk-theme Dracula
  gset org.gnome.desktop.wm.preferences theme Dracula
}
remover() {
  gsettings reset org.gnome.desktop.interface gtk-theme
  gsettings reset org.gnome.desktop.wm.preferences theme
  rm -rf "$HOME/.themes/Dracula"
}
