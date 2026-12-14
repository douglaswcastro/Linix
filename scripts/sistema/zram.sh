#!/usr/bin/env bash
# nome: Memória comprimida (zram)
# descricao: Swap comprimida na RAM: mais folga em máquinas com pouca memória
# icone: media-flash-symbolic
# verificar: apt_instalado zram-tools && systemctl is-enabled --quiet zramswap.service

instalar() {
  apt_instalar zram-tools
  printf 'ALGO=zstd\nPERCENT=50\nPRIORITY=100\n' | sudo tee /etc/default/zramswap >/dev/null
  # Com zram, trocar cedo é barato: swappiness alto é o recomendado.
  printf 'vm.swappiness=150\nvm.page-cluster=0\n' | sudo tee /etc/sysctl.d/99-linix-zram.conf >/dev/null
  sudo sysctl --system >/dev/null
  sudo systemctl enable zramswap.service
  # O pacote acabou de ligar a zram sozinho; religar sem pausa às vezes encontra o dispositivo ocupado.
  sudo systemctl stop zramswap.service || true
  sudo udevadm settle || true
  if ! sudo systemctl start zramswap.service; then
    sleep 3
    sudo systemctl reset-failed zramswap.service || true
    sudo systemctl start zramswap.service || { sudo journalctl -u zramswap.service -n 20 --no-pager; falhar "A zram não iniciou."; }
  fi
  zramctl
}
remover() {
  apt_remover zram-tools
  sudo rm -f /etc/sysctl.d/99-linix-zram.conf
  # Desfaz também o que a "Otimização completa" grava para o zram.
  if [ -f /etc/sysctl.d/99-otimizacao.conf ]; then
    sudo sed -i '/^vm.swappiness=/d; /^vm.page-cluster=/d' /etc/sysctl.d/99-otimizacao.conf
  fi
  sudo sysctl -w vm.swappiness=60 vm.page-cluster=3
}
