#!/usr/bin/env bash
# nome: Atualizar tudo
# descricao: Atualiza pacotes APT, Flatpaks e Snaps
# icone: software-update-available-symbolic
# acao: sim
# destaque: sim

instalar() {
  apt_atualizar --forcar
  apt_ full-upgrade -y
  if command -v flatpak >/dev/null; then sudo flatpak update --system -y; flatpak update --user -y; fi
  if command -v snap >/dev/null; then sudo snap refresh; fi
  if [ -e /var/run/reboot-required ]; then aviso "Reinicie para concluir a atualização."; fi
}
