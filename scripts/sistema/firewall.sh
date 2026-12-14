#!/usr/bin/env bash
# nome: Firewall (UFW)
# descricao: Bloqueia conexões de entrada e instala a interface Gufw
# verificar: apt_instalado gufw && grep -qx ENABLED=yes /etc/ufw/ufw.conf

instalar() {
  apt_instalar ufw gufw
  sudo ufw default deny incoming
  sudo ufw default allow outgoing
  # Não derruba quem administra a máquina por SSH.
  if systemctl is-active --quiet ssh || systemctl is-active --quiet ssh.socket; then sudo ufw allow OpenSSH; fi
  sudo ufw --force enable
}
remover() { sudo ufw disable; apt_remover gufw; }
