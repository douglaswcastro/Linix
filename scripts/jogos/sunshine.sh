#!/usr/bin/env bash
# nome: Sunshine
# descricao: Transmite os jogos deste computador para o Moonlight
# flatpak: dev.lizardbyte.app.Sunshine
# confirmar: Quem você parear vê a tela e controla este computador. Só pareie aparelhos seus.
# palavras: streaming moonlight

instalar() {
  flatpak_instalar dev.lizardbyte.app.Sunshine
  info "Para os controles remotos funcionarem, rode: flatpak run --command=additional-install.sh dev.lizardbyte.app.Sunshine"
  info "Se rodar, desfaça antes de remover o Sunshine: flatpak run --command=remove-additional-install.sh dev.lizardbyte.app.Sunshine"
}
remover() {
  # O script que desfaz os controles vai embora com o Flatpak.
  if [ -e /etc/udev/rules.d/60-sunshine.rules ]; then
    aviso "Você ativou os controles remotos. Para desfazer antes: flatpak run --command=remove-additional-install.sh dev.lizardbyte.app.Sunshine"
    perguntar "Remover o Sunshine mesmo assim?" || falhar "Nada foi removido."
  fi
  flatpak_remover dev.lizardbyte.app.Sunshine
}
