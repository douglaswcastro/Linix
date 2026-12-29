#!/usr/bin/env bash
# nome: Desligar o touchpad com mouse
# descricao: Como no Windows: desliga ao conectar um mouse e volta ao desconectar
# icone: input-touchpad-symbolic
# verificar: test "$(gsettings get org.gnome.desktop.peripherals.touchpad send-events)" = "'disabled-on-external-mouse'"
# requer: [[ ${XDG_CURRENT_DESKTOP:-} == *GNOME* ]] && gsettings range org.gnome.desktop.peripherals.touchpad send-events | grep -q disabled-on-external-mouse && udevadm info --export-db | grep -qx 'E: ID_INPUT_TOUCHPAD=1'
# requer_aviso: Precisa de um touchpad e do GNOME
# confirmar: O receptor USB de um mouse sem fio conta como mouse, mesmo com o mouse desligado. Se ficar sem ponteiro, tire o receptor da porta USB.
# palavras: trackpad mouse notebook

instalar() {
  gset org.gnome.desktop.peripherals.touchpad send-events disabled-on-external-mouse
  # O gset só avisa quando a chave não existe; aqui isso é falha.
  bash -c "$(meta verificar)" || falhar "O touchpad não foi configurado."
}
remover() {
  # Só desfaz o que este item fez: um touchpad desligado por escolha continua desligado.
  if bash -c "$(meta verificar)"; then gsettings reset org.gnome.desktop.peripherals.touchpad send-events; fi
}
