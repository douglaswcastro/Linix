#!/usr/bin/env bash
# LINIX - ponto de entrada. Sem argumentos abre a interface gráfica.
# Veja "./linix.sh ajuda" para usar pelo terminal.
set -eu
RAIZ="$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

# Idioma da interface: o único lugar que o detecta. Português é a origem; o que não for es, é en.
case "${LINIX_IDIOMA:-}" in
  pt|en|es) ;;
  *)
    idioma="${LANGUAGE:-}"; idioma="${idioma%%:*}"
    idioma="${idioma:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
    case "$idioma" in
      ""|C|C.*|POSIX|pt*) LINIX_IDIOMA=pt ;;
      es*) LINIX_IDIOMA=es ;;
      *) LINIX_IDIOMA=en ;;
    esac ;;
esac
export LINIX_IDIOMA
# shellcheck source=lib/linix.lib.sh
. "$RAIZ/lib/linix.lib.sh"

if [ "$(id -u)" -eq 0 ]; then
  printf '%s\n' "$(t "Não rode o Linix como root: ele pede a senha só quando precisa.")" >&2
  exit 1
fi

tem_gtk() {
  python3 -c 'import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Vte", "2.91")
from gi.repository import Gtk, Vte' 2>/dev/null
}

if [ $# -eq 0 ]; then
  set -- menu
  if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    if tem_gtk; then
      set -- gui
    elif [ -t 0 ]; then
      printf '%s\n' "$(t "A interface gráfica precisa de: %s" "python3-gi gir1.2-gtk-3.0 gir1.2-vte-2.91")"
      opcoes="[S/n]"
      [ "$LINIX_IDIOMA" != en ] || opcoes="[Y/n]"
      read -rp "$(t "Instalar agora?") $opcoes " r
      if [[ ! $r =~ ^[nN] ]]; then
        sudo apt-get update && sudo apt-get install -y python3-gi gir1.2-gtk-3.0 gir1.2-vte-2.91 && set -- gui
      fi
    fi
  fi
fi

export PYTHONDONTWRITEBYTECODE=1
exec python3 "$RAIZ/app/main.py" "$@"
