#!/usr/bin/env bash
# Instala ou atualiza o Linix com a última release.
#   curl -fsSL https://raw.githubusercontent.com/douglaswcastro/Linix/main/instalar.sh | bash
set -euo pipefail
principal() {
  local base=https://github.com/douglaswcastro/Linix/releases/latest/download pasta
  command -v apt-get >/dev/null || { echo "O Linix precisa do Ubuntu ou de um derivado." >&2; exit 1; }
  pasta="$(mktemp -d)"
  # shellcheck disable=SC2064
  trap "rm -rf '$pasta'" EXIT
  chmod 755 "$pasta"
  cd "$pasta"
  curl -fL --retry 3 -O "$base/linix.deb" -O "$base/linix.deb.sha256"
  sha256sum -c linix.deb.sha256
  sudo apt-get -o DPkg::Lock::Timeout=300 update || echo "Nem todos os repositórios responderam; seguindo com os disponíveis."
  sudo apt-get -o DPkg::Lock::Timeout=300 install -y "$pasta/linix.deb"
  echo "Pronto! Abra o Linix pelo menu de aplicativos ou digite: linix"
}
principal
