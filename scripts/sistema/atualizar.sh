#!/usr/bin/env bash
# nome: Atualizar tudo
# descricao: Atualiza pacotes APT, Flatpaks, Snaps e os Craft Apps instalados
# icone: software-update-available-symbolic
# acao: sim
# destaque: sim

instalar() {
  local falhas=0
  # A falha de uma parte não impede as outras nem esconde o aviso de reinício.
  apt_atualizar --forcar
  apt_ full-upgrade -y || falhas=1
  if command -v flatpak >/dev/null; then
    sudo flatpak update --system -y || falhas=1
    flatpak update --user -y || falhas=1
  fi
  if command -v snap >/dev/null; then sudo snap refresh || falhas=1; fi
  bash "$LINIX_RAIZ/lib/item.sh" instalar "$LINIX_RAIZ/scripts/craft/atualizar.sh" || falhas=1
  if [ -e /var/run/reboot-required ]; then aviso "Reinicie para concluir a atualização."; fi
  [ $falhas = 0 ]
}
