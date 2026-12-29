#!/usr/bin/env bash
# nome: Microsoft Edge
# descricao: Navegador da Microsoft
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: apt_instalado microsoft-edge-stable

# O pacote cadastra o próprio repositório. Um segundo cadastro, com outra chave, faria o apt parar.
instalar() {
  baixar 'https://go.microsoft.com/fwlink?linkid=2149051' "$LINIX_TMP/edge.deb"
  chmod 755 "$LINIX_TMP"
  apt_instalar "$LINIX_TMP/edge.deb"
}
remover() { apt_remover microsoft-edge-stable; }
