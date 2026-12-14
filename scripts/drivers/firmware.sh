#!/usr/bin/env bash
# nome: Atualizar firmware
# descricao: BIOS, SSD e periféricos compatíveis com o fwupd
# icone: application-x-firmware-symbolic
# acao: sim
# reiniciar: sim
# confirmar: Mantenha o notebook na tomada e não desligue durante a atualização de firmware.

instalar() {
  local r=0
  apt_instalar fwupd
  sudo fwupdmgr refresh --force
  # Código 2 significa "nada para fazer".
  sudo fwupdmgr update || r=$?
  [ $r -eq 0 ] || [ $r -eq 2 ]
}
