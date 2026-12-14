#!/usr/bin/env bash
# nome: Nordic
# descricao: Tema escuro em azul gelado
# icone: weather-snow-symbolic
# palavras: tema janelas nord azul
# verificar: test -d "$HOME/.themes/Nordic"

instalar() {
  baixar https://github.com/EliverLara/Nordic/releases/latest/download/Nordic.tar.xz "$LINIX_TMP/nordic.tar.xz"
  mkdir -p "$HOME/.themes"
  tar -xJf "$LINIX_TMP/nordic.tar.xz" -C "$HOME/.themes"
  gset org.gnome.desktop.interface color-scheme prefer-dark
  gset org.gnome.desktop.interface gtk-theme Nordic
}
remover() { largar_tema gtk-theme Nordic; rm -rf "$HOME/.themes/Nordic"; }
