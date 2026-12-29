#!/usr/bin/env bash
# nome: DaVinci Resolve
# descricao: Editor de vídeo profissional. Instala a partir do .zip do site oficial
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: test -x /opt/resolve/bin/resolve
# confirmar: A Blackmagic exige cadastro para baixar. Baixe antes o .zip para Linux na pasta Downloads; se ele não estiver lá, o Linix abre o site para você.

instalar() {
  local pasta zip run
  pasta="$(xdg-user-dir DOWNLOAD 2>/dev/null || echo "$HOME/Downloads")"
  zip="$(find "$pasta" -maxdepth 2 -name 'DaVinci_Resolve_*_Linux.zip' -printf '%T@ %p\n' 2>/dev/null | sort -rn | head -n 1 | cut -d' ' -f2-)"
  if [ -z "$zip" ]; then
    xdg-open https://www.blackmagicdesign.com/products/davinciresolve >/dev/null 2>&1 || true
    falhar "Baixe o .zip para Linux em %s e rode este item de novo." "$pasta"
  fi
  info "Usando %s" "$zip"
  apt_atualizar
  local t=""
  if apt_existe libapr1t64; then t=t64; fi  # sufixo usado do Ubuntu 24.04 em diante
  apt_instalar unzip libapr1$t libaprutil1$t libasound2$t libglib2.0-0$t libxcb-cursor0 ocl-icd-libopencl1 fakeroot xorriso
  # São vários GB: extrai ao lado do .zip, e não em /tmp (que costuma ficar na RAM).
  EXTRAIDO="$(mktemp -d "$pasta/.linix-resolve.XXXXXX")"
  trap 'rm -rf "$EXTRAIDO"' EXIT
  unzip -q "$zip" -d "$EXTRAIDO"
  run="$(find "$EXTRAIDO" -name 'DaVinci_Resolve_*_Linux.run' | head -n 1)"
  [ -n "$run" ] || falhar "Instalador não encontrado dentro do .zip."
  chmod +x "$run"
  # O instalador procura nomes de pacote anteriores à transição t64 do Ubuntu 24.04.
  sudo SKIP_PACKAGE_CHECK=1 "$run" -i
  # Bibliotecas antigas embutidas que impedem o programa de abrir em distros atuais.
  sudo mkdir -p /opt/resolve/libs/desativadas
  sudo find /opt/resolve/libs -maxdepth 1 \( -name 'libglib-2.0.so*' -o -name 'libgio-2.0.so*' -o -name 'libgmodule-2.0.so*' -o -name 'libgobject-2.0.so*' \) \
    -exec mv -t /opt/resolve/libs/desativadas {} +
}
