#!/usr/bin/env bash
# nome: adw-gtk3
# descricao: Deixa os programas antigos com a cara dos novos do GNOME
# icone: applications-graphics-symbolic
# palavras: tema janelas adwaita libadwaita
# verificar: test -d "$HOME/.themes/adw-gtk3"

instalar() {
  local pagina=https://github.com/lassekongo83/adw-gtk3/releases v
  # O nome do arquivo leva o número da versão, que aparece no endereço da última release.
  v="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "$pagina/latest")"
  v="${v##*/}"
  baixar "$pagina/download/$v/adw-gtk3$v.tar.xz" "$LINIX_TMP/adw.tar.xz"
  mkdir -p "$HOME/.themes"
  tar -xJf "$LINIX_TMP/adw.tar.xz" -C "$HOME/.themes"
  usar_tema gtk-theme adw-gtk3 adw-gtk3-dark
}
remover() { largar_tema gtk-theme adw-gtk3; rm -rf "$HOME/.themes/adw-gtk3" "$HOME/.themes/adw-gtk3-dark"; }
