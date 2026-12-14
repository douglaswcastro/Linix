#!/usr/bin/env bash
# nome: Dock flutuante
# descricao: Dock embaixo, que se esconde, e minimiza ao clicar no ícone
# icone: view-dual-symbolic
# verificar: test "$(gsettings get org.gnome.shell.extensions.dash-to-dock extend-height)" = false
# requer: gsettings writable org.gnome.shell.extensions.dash-to-dock extend-height
# requer_aviso: Precisa da dock do Ubuntu

D=org.gnome.shell.extensions.dash-to-dock
instalar() {
  gset $D dock-position BOTTOM
  gset $D extend-height false
  gset $D dock-fixed false
  gset $D intellihide true
  gset $D click-action minimize-or-previews
}
remover() {
  local c
  for c in dock-position extend-height dock-fixed intellihide click-action; do gsettings reset $D $c; done
}
