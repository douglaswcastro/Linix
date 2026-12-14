#!/usr/bin/env bash
# nome: WhiteSur (estilo macOS)
# descricao: Tema, ícones e cursor inspirados no macOS
# icone: preferences-desktop-appearance-symbolic
# palavras: mac apple
# verificar: test -d "$HOME/.themes/WhiteSur-Dark"

instalar() {
  apt_instalar git sassc libglib2.0-dev-bin libxml2-utils gnome-tweaks gnome-shell-extensions
  local r
  for r in gtk-theme icon-theme cursors; do clonar "https://github.com/vinceliuice/WhiteSur-$r" "$LINIX_TMP/$r"; done
  ( cd "$LINIX_TMP/gtk-theme" && ./install.sh -d "$HOME/.themes" -c dark -c light -l )
  ( cd "$LINIX_TMP/icon-theme" && ./install.sh )
  ( cd "$LINIX_TMP/cursors" && ./install.sh )
  gset org.gnome.desktop.interface color-scheme prefer-dark
  gset org.gnome.desktop.interface gtk-theme WhiteSur-Dark
  gset org.gnome.desktop.interface icon-theme WhiteSur
  gset org.gnome.desktop.interface cursor-theme WhiteSur-cursors
}
remover() {
  local c
  for c in gtk-theme icon-theme cursor-theme; do gsettings reset org.gnome.desktop.interface $c; done
  rm -rf "$HOME"/.themes/WhiteSur-* "$HOME"/.local/share/icons/WhiteSur*
  info "Tema padrão restaurado."
}
