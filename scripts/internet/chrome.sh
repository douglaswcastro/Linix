#!/usr/bin/env bash
# nome: Google Chrome
# descricao: Navegador do Google
# verificar: apt_instalado google-chrome-stable

instalar() {
  baixar https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb "$LINIX_TMP/chrome.deb"
  chmod 755 "$LINIX_TMP"
  apt_instalar "$LINIX_TMP/chrome.deb"
}
remover() { apt_remover google-chrome-stable; }
