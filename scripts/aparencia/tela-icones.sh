#!/usr/bin/env bash
# nome: Ícones Tela
# descricao: Ícones planos e coloridos
# icone: view-app-grid-symbolic
# verificar: ls -d "$HOME"/.local/share/icons/Tela*

instalar() {
  apt_instalar git
  clonar https://github.com/vinceliuice/Tela-icon-theme "$LINIX_TMP/tela"
  ( cd "$LINIX_TMP/tela" && ./install.sh )
  gset org.gnome.desktop.interface icon-theme Tela-dark
}
remover() { gsettings reset org.gnome.desktop.interface icon-theme; rm -rf "$HOME"/.local/share/icons/Tela*; }
