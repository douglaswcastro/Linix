#!/usr/bin/env bash
# nome: Cursor
# descricao: Editor com inteligência artificial, baseado no VS Code
# verificar: apt_instalado cursor
# palavras: ia ai

instalar() {
  local arq
  case "$(dpkg --print-architecture)" in
    amd64) arq=x64 ;;
    arm64) arq=arm64 ;;
    *) falhar "O Cursor não tem pacote para esta arquitetura." ;;
  esac
  baixar "https://api2.cursor.sh/updates/download/golden/linux-$arq-deb/cursor/latest" "$LINIX_TMP/cursor.deb"
  chmod 755 "$LINIX_TMP"
  apt_instalar "$LINIX_TMP/cursor.deb"
}
remover() { apt_remover cursor; }
