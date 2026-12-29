#!/usr/bin/env bash
# nome: Ubisoft Connect
# descricao: Loja da Ubisoft, executada com o Proton
# requer: test "$(dpkg --print-architecture)" = amd64 && [[ ! "$(codinome)" =~ ^(noble|oracular|plucky|questing)$ ]]
# requer_aviso: Precisa de processador Intel ou AMD de 64 bits. Do Ubuntu 24.04 ao 25.10 não dá para conferir a assinatura do instalador
# verificar: test -f "$HOME/.local/share/applications/linix-ubisoft-connect.desktop"
# confirmar: Não é oficial no Linux e pode parar após atualizações da Ubisoft. Rainbow Six Siege não funciona, por causa do anticheat. Instala também o Bottles; a primeira loja com Proton ocupa mais 3 GB.
# palavras: ubisoft uplay assassins creed far cry siege

PROTON_ID=ubisoft-connect
PROTON_NOME="Ubisoft Connect"
PROTON_LOJA=ubisoft
PROTON_PROGRAMA="drive_c/Program Files (x86)/Ubisoft/Ubisoft Game Launcher/UbisoftConnect.exe"
# shellcheck source=../../lib/proton.sh
. "$LINIX_RAIZ/lib/proton.sh"

# O osslsigncode 2.8 e o 2.9 não conferem o carimbo de tempo da Microsoft: por isso o "requer".
instalar() {
  local baixado="$LINIX_TMP/UbisoftConnectInstaller.exe"
  proton_preparar
  baixar https://static3.cdn.ubi.com/orbit/launcher_installer/UbisoftConnectInstaller.exe "$baixado"
  proton_conferir "$baixado" "UBISOFT ENTERTAINMENT INC." "$LINIX_RAIZ/dados/certificados/microsoft-identidade-2020.pem"
  proton_executar "$baixado" /S
  [ "$PROTON_CODIGO" = 0 ] || proton_pronto_no_limite || proton_falhou "$PROTON_CODIGO"
  proton_atalho
}

remover() { proton_remover; }
