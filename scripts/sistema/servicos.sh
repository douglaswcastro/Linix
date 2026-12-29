#!/usr/bin/env bash
# nome: Escolher serviços
# descricao: Liga ou desliga impressora, Bluetooth e outros, um por um
# icone: preferences-system-symbolic
# acao: sim
# palavras: cups bluetooth
# confirmar: Para cada serviço, responda s para mudar ou Enter para deixar como está. Não desligue o Bluetooth se usa teclado ou mouse sem fio.

# trocar "descrição" unidade [unidades que a reativariam sozinhas]
trocar() {
  local nome="$1"; shift
  case "$(systemctl is-enabled "$1" 2>/dev/null || true)" in
    enabled)
      if perguntar "%s: LIGADO. Desligar?" "$nome"; then sudo systemctl disable --now "$@"; fi ;;
    disabled)
      if perguntar "%s: desligado. Ligar?" "$nome"; then sudo systemctl enable --now "$@"; fi ;;
  esac
}
instalar() {
  # Com -s, "sim para tudo" inverteria todos os serviços de uma vez.
  [ "${LINIX_SIM:-0}" != 1 ] || falhar "Este item precisa das suas respostas; rode sem -s."
  trocar "$(t "Impressão")" cups.service cups.socket cups.path
  trocar "$(t "Busca de impressoras na rede")" cups-browsed.service
  trocar "$(t "Bluetooth")" bluetooth.service
  trocar "$(t "Modem 3G/4G")" ModemManager.service
  trocar "$(t "Descoberta de aparelhos na rede")" avahi-daemon.service avahi-daemon.socket
  trocar "$(t "Relatórios de erro do Ubuntu")" apport.service
}
