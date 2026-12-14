#!/usr/bin/env bash
# nome: Colloid
# descricao: Tema moderno de cantos arredondados
# icone: applications-graphics-symbolic
# verificar: test -d "$HOME/.themes/Colloid-Dark"

instalar() {
  apt_instalar git sassc
  clonar https://github.com/vinceliuice/Colloid-gtk-theme "$LINIX_TMP/colloid"
  ( cd "$LINIX_TMP/colloid" && ./install.sh -d "$HOME/.themes" )
  gset org.gnome.desktop.interface color-scheme prefer-dark
  gset org.gnome.desktop.interface gtk-theme Colloid-Dark
}
remover() { gsettings reset org.gnome.desktop.interface gtk-theme; rm -rf "$HOME"/.themes/Colloid*; }
