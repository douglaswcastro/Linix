#!/usr/bin/env bash
# nome: Epic Games Launcher
# descricao: Loja oficial da Epic, em versão prévia para Linux
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: apt_instalado epic-games-launcher
# confirmar: Versão prévia oficial. Alguns jogos, principalmente com anticheat, não funcionam no Linux.
# palavras: epic egs fortnite loja

instalar() {
  local deb="$LINIX_TMP/epic-games.deb"
  baixar https://launcher-public-service-prod06.ol.epicgames.com/launcher/api/installer/download/EpicGamesLauncher-x86_64.deb "$deb"
  # A Epic não publica um hash e o link muda de versão: confere ao menos o que o pacote diz ser.
  [ "$(dpkg-deb -f "$deb" Package)" = epic-games-launcher ] && [ "$(dpkg-deb -f "$deb" Architecture)" = amd64 ] ||
    falhar "O arquivo baixado não é o Epic Games Launcher para este computador."
  chmod 755 "$LINIX_TMP"
  apt_instalar "$deb"
}
remover() {
  aviso "Jogos e dados continuam no computador. Para apagá-los, use antes, no próprio launcher: Settings > About > Remove launcher data."
  apt_remover epic-games-launcher
}
