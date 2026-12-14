#!/usr/bin/env bash
# nome: Ponteiro Bibata
# descricao: Ponteiro do mouse arredondado, preto ou branco
# icone: input-mouse-symbolic
# palavras: cursor mouse
# verificar: test -d "$HOME/.local/share/icons/Bibata-Modern-Ice"

instalar() {
  local cor
  mkdir -p "$HOME/.local/share/icons"
  for cor in Ice Classic; do
    baixar "https://github.com/ful1e5/Bibata_Cursor/releases/latest/download/Bibata-Modern-$cor.tar.xz" "$LINIX_TMP/bibata.tar.xz"
    tar -xJf "$LINIX_TMP/bibata.tar.xz" -C "$HOME/.local/share/icons"
  done
  gset org.gnome.desktop.interface cursor-theme Bibata-Modern-Ice
}
remover() { largar_tema cursor-theme Bibata-Modern; rm -rf "$HOME"/.local/share/icons/Bibata-Modern-{Ice,Classic}; }
