#!/usr/bin/env bash
# nome: Economia de bateria (TLP)
# descricao: Ajustes automáticos de energia para notebook
# requer: ls /sys/class/power_supply/BAT*
# requer_aviso: Este computador não tem bateria
# icone: battery-good-symbolic
# verificar: apt_instalado tlp
# reiniciar: sim
# palavras: energia notebook
# confirmar: O TLP substitui os modos de energia do GNOME (Economia, Equilibrado e Desempenho), que somem do menu. Remover o TLP traz os modos de volta.

instalar() {
  ls /sys/class/power_supply/BAT* >/dev/null 2>&1 || falhar "Nenhuma bateria encontrada neste computador."
  apt_instalar tlp
  # Os dois disputam os mesmos controles. Conforme a versão do Ubuntu, o próprio APT
  # já remove o power-profiles-daemon; se ele continuar instalado, desliga.
  if apt_instalado power-profiles-daemon; then sudo systemctl mask --now power-profiles-daemon.service; fi
  sudo systemctl enable --now tlp.service
}
remover() {
  apt_remover tlp
  # Se o usuário recusou a remoção no APT, não mexe no resto.
  if apt_instalado tlp; then falhar "O TLP continua instalado."; fi
  sudo systemctl unmask power-profiles-daemon.service
  apt_instalar power-profiles-daemon
  sudo systemctl start power-profiles-daemon.service || aviso "Reinicie para os modos de energia voltarem."
}
