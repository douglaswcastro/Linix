#!/usr/bin/env bash
# nome: Steam
# descricao: Loja da Valve com as bibliotecas Vulkan de 32 bits
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: apt_instalado steam-launcher || apt_instalado steam-installer || apt_instalado steam:i386

instalar() {
  ativar_i386
  if apt_existe steam-installer; then apt_instalar steam-installer; else apt_instalar steam; fi
  apt_instalar mesa-vulkan-drivers mesa-vulkan-drivers:i386 libgl1-mesa-dri:i386 vulkan-tools
  info "Na Steam: Configurações > Compatibilidade para ativar o Proton em todos os jogos."
}
remover() {
  local p
  for p in steam-launcher steam-installer steam:i386; do
    if apt_instalado "$p"; then apt_remover "$p"; fi
  done
}
