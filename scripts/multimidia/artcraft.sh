#!/usr/bin/env bash
# nome: ArtCraft
# descricao: Criação de imagens e vídeos com inteligência artificial
# verificar: apt_instalado art-craft
# palavras: ia ai gerar arte storytold

# Não há repositório APT: usa o .deb da release mais recente no GitHub.
instalar() {
  local arq url arquivo
  case "$(dpkg --print-architecture)" in
    amd64) arq=x86_64 ;;
    arm64) arq=aarch64 ;;
    *) falhar "O ArtCraft não tem pacote para esta arquitetura." ;;
  esac
  baixar https://api.github.com/repos/storytold/artcraft/releases/latest "$LINIX_TMP/artcraft.json"
  url="$(grep -oE "https://[^\"]+-linux-$arq\.deb" "$LINIX_TMP/artcraft.json" | head -n 1)" || true
  [ -n "$url" ] || falhar "A versão mais recente do ArtCraft não traz um .deb para $arq."
  arquivo="${url##*/}"
  baixar "$url" "$LINIX_TMP/$arquivo"
  baixar "${url%/*}/SHA256SUMS.txt" "$LINIX_TMP/artcraft.sums"
  info "Conferindo o arquivo baixado"
  ( cd "$LINIX_TMP" && grep -E " [ *]?$arquivo\$" artcraft.sums | sha256sum -c - ) || falhar "O arquivo baixado não confere com o original."
  chmod 755 "$LINIX_TMP"
  apt_instalar "$LINIX_TMP/$arquivo"
}
remover() { apt_remover art-craft; }
