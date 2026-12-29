#!/usr/bin/env bash
# nome: Controles de videogame
# descricao: Testa o controle e libera o acesso a controles USB e Bluetooth
# icone: input-gaming-symbolic
# apt: jstest-gtk steam-devices
# verificar: apt_instalado jstest-gtk && { apt_instalado steam-devices || apt_instalado steam-launcher; }
# palavras: joystick gamepad

instalar() {
  # O steam-devices conflita com o steam-launcher: instalá-lo removeria a Steam.
  if apt_instalado steam-launcher; then
    info "A Steam da Valve já cuida do acesso aos controles; o steam-devices fica de fora."
    apt_instalar jstest-gtk
  else
    apt_instalar jstest-gtk steam-devices
  fi
}
# As regras de acesso ficam, porque servem a outros jogos.
remover() { apt_remover jstest-gtk; }
