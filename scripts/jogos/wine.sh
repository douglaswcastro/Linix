#!/usr/bin/env bash
# nome: Wine
# descricao: Compatibilidade com programas do Windows (repositório oficial WineHQ)
# verificar: apt_instalado winehq-stable || apt_instalado winehq-staging || apt_instalado wine

instalar() {
  local base c
  c="$(codinome)"
  base="https://dl.winehq.org/wine-builds"
  if url_existe "$base/ubuntu/dists/$c/winehq-$c.sources"; then
    ativar_i386
    baixar "$base/winehq.key" "$LINIX_TMP/winehq.key"
    baixar "$base/ubuntu/dists/$c/winehq-$c.sources" "$LINIX_TMP/winehq.sources"
    sudo install -D -m 644 "$LINIX_TMP/winehq.key" /etc/apt/keyrings/winehq-archive.key
    sudo install -m 644 "$LINIX_TMP/winehq.sources" "/etc/apt/sources.list.d/winehq-$c.sources"
    apt_atualizar --forcar
    if apt_existe winehq-stable; then
      apt_ install -y --install-recommends winehq-stable winetricks
    else
      apt_ install -y --install-recommends winehq-staging winetricks
    fi
  else
    aviso "WineHQ sem pacotes para %s; usando a versão do Ubuntu." "$c"
    apt_instalar wine winetricks
  fi
}
remover() {
  local p
  for p in winehq-stable winehq-staging wine; do
    if apt_instalado "$p"; then apt_remover "$p"; fi
  done
  sudo rm -f /etc/apt/sources.list.d/winehq-*.sources /etc/apt/keyrings/winehq-archive.key
}
