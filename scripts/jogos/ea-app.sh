#!/usr/bin/env bash
# nome: EA app
# descricao: Loja da EA, executada com o Proton
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: test -f "$HOME/.local/share/applications/linix-ea-app.desktop"
# confirmar: Não é oficial no Linux e pode parar após atualizações da EA. Jogos com o anticheat da EA, como Battlefield e EA FC recentes, não funcionam. Instala também o Bottles.
# palavras: ea origin electronic arts battlefield sims

PROTON_ID=ea-app
PROTON_NOME="EA app"
PROTON_LOJA=ea
PROTON_PROGRAMA="drive_c/Program Files/Electronic Arts/EA Desktop"
# shellcheck source=../../lib/proton.sh
. "$LINIX_RAIZ/lib/proton.sh"

# O EA app se atualiza em pastas com o número da versão; usa a maior.
proton_achar() {
  local pasta="$PROTON_PREFIXO/$PROTON_PROGRAMA" exe
  exe="$(find "$pasta" -maxdepth 3 -name EALauncher.exe -path "$pasta/[0-9]*" 2>/dev/null | sort -V | tail -n 1)"
  [ -n "$exe" ] || exe="$(find "$pasta" -maxdepth 3 -name EALauncher.exe 2>/dev/null | sort -V | tail -n 1)"
  if [ -n "$exe" ]; then printf '%s\n' "$exe"; fi
}

instalar() {
  local baixado="$LINIX_TMP/EAappInstaller.exe"
  proton_preparar
  baixar https://origin-a.akamaihd.net/EA-Desktop-Client-Download/installer-releases/EAappInstaller.exe "$baixado"
  proton_conferir "$baixado" "Electronic Arts, Inc."
  proton_executar "$baixado" /S EAX_LAUNCH_CLIENT=0
  # 3 é o "concluído, reinicie" dos instaladores do Windows.
  case $PROTON_CODIGO in 0|3) ;; *) proton_pronto_no_limite || proton_falhou "$PROTON_CODIGO" ;; esac
  proton_atalho
}

remover() { proton_remover; }
