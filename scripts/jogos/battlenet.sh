#!/usr/bin/env bash
# nome: Battle.net
# descricao: Loja da Blizzard, executada com o Proton
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: test -f "$HOME/.local/share/applications/linix-battlenet.desktop"
# confirmar: Não é oficial no Linux. Call of Duty não funciona, por causa do anticheat. No fim abre uma janela de login: não entre nela, o Linix a fecha sozinho em cerca de 1 minuto. Instala também o Bottles; a primeira loja com Proton ocupa mais 3 GB.
# palavras: blizzard bnet battle.net warcraft wow diablo overwatch starcraft hearthstone

PROTON_ID=battlenet
PROTON_NOME="Battle.net"
PROTON_LOJA=battlenet
PROTON_PROGRAMA="drive_c/Program Files (x86)/Battle.net/Battle.net Launcher.exe"
# shellcheck source=../../lib/proton.sh
. "$LINIX_RAIZ/lib/proton.sh"

BNET_ESPERA=${LINIX_BNET_ESPERA:-60}        # para o Wine gravar o registro antes de fechar
BNET_INTERVALO=${LINIX_BNET_INTERVALO:-5}

# O instalador abre o cliente e não termina: é a janela de login que mostra que acabou.
bnet_aberto() {
  local pid programa
  [ -n "$(proton_achar)" ] || return 1
  for pid in $(proton_processos); do
    if [ "$(cat "/proc/$pid/comm" 2>/dev/null)" = Battle.net.exe ]; then return 0; fi
    # O Wine também mostra o caminho de Windows do programa como primeiro argumento.
    programa=""
    { IFS= read -r -d '' programa < "/proc/$pid/cmdline"; } 2>/dev/null || true
    case $programa in *\\Battle.net.exe|*/Battle.net.exe) return 0 ;; esac
  done
  return 1
}

bnet_completo() {
  [ -n "$(proton_achar)" ] &&
    [ -n "$(find "$(dirname "$PROTON_PREFIXO/$PROTON_PROGRAMA")" -maxdepth 2 -name Battle.net.exe)" ]
}

instalar() {
  local baixado="$LINIX_TMP/Battle.net-Setup.exe" fim codigo=0 saiu=""
  proton_preparar
  baixar "https://downloader.battle.net/download/getInstaller?os=win&installer=Battle.net-Setup.exe" "$baixado"
  proton_conferir "$baixado" "Blizzard Entertainment, Inc."

  proton_copiar "$baixado"
  info "Instalando o Battle.net. O primeiro uso também baixa o Proton e pode demorar."
  # Em segundo plano o Ctrl+C não chega a ele: quem o encerra é a limpeza.
  "${PROTON_RODAR[@]}" "$PROTON_EXE" --lang=enUS '--installpath=C:\Program Files (x86)\Battle.net' &
  PROTON_PID=$!
  fim=$((SECONDS + PROTON_LIMITE))
  while kill -0 "$PROTON_PID" 2>/dev/null; do
    if bnet_aberto; then
      info "Battle.net instalado. A janela de login fecha em %s segundos; não entre nela agora." "$BNET_ESPERA"
      sleep "$BNET_ESPERA"
      break
    fi
    if [ "$SECONDS" -ge "$fim" ]; then
      bnet_completo || proton_falhou 124
      aviso "O tempo acabou, mas o Battle.net está instalado. Fechando o instalador."
      break
    fi
    sleep "$BNET_INTERVALO"
  done
  if ! kill -0 "$PROTON_PID" 2>/dev/null; then
    wait "$PROTON_PID" || codigo=$?
    PROTON_PID="" saiu=" $(t "(código %s)" "$codigo")"
  fi
  proton_encerrar
  bnet_completo || falhar "O instalador terminou%s, mas o Battle.net não ficou completo." "$saiu"
  proton_atalho
}

remover() { proton_remover; }
