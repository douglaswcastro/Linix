#!/usr/bin/env bash
# Otimização + visual para qualquer notebook Ubuntu (GNOME).
# Uso: sudo bash otimizar-ubuntu-geral.sh        (pergunta o que manter)
#      sudo bash otimizar-ubuntu-geral.sh -y     (aceita tudo sem perguntar)
set -u
# Idioma: o Linix passa LINIX_IDIOMA pelo sudo. Sozinho, sem a lib ou sem a variável, sai em português.
case "${LINIX_IDIOMA:-}" in pt|en|es) ;; *) LINIX_IDIOMA=pt ;; esac
EU="$(readlink -f "${BASH_SOURCE[0]}")"; LIB="${EU%/*}/lib/linix.lib.sh"
# Roda como root: só carrega a lib do mesmo dono deste script, nunca uma que outro usuário pôs ao lado.
if [ -f "$LIB" ] && [ "$(stat -c %u "$LIB")" = "$(stat -c %u "$EU")" ]; then
  . "$LIB"
else
  # shellcheck disable=SC2059
  t(){ if [ $# -gt 1 ]; then printf -- "$@"; else printf '%s' "$1"; fi; }
fi
[ "$EUID" -eq 0 ] || { echo "$(t "Rode com: sudo bash %s" "$0")"; exit 1; }
U=${SUDO_USER:-}; [ -n "$U" ] || { echo "$(t "Rode via sudo a partir do seu usuário.")"; exit 1; }
UID_U=$(id -u "$U"); AUTO=0; [ "${1:-}" = "-y" ] && AUTO=1
RAM_MB=$(awk '/MemTotal/{print int($2/1024)}' /proc/meminfo)
log(){ printf '\n\033[1;35m== %s ==\033[0m\n' "$*"; }
OPCOES="$(t "[s/N]")" # sem tradução continua [s/N]; s e y valem sempre
ask(){ [ $AUTO = 1 ] && return 1; read -rp "$1 $OPCOES " r; [[ $r =~ ^[sSyY] ]]; }
URUN(){ sudo -u "$U" DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$UID_U/bus XDG_RUNTIME_DIR=/run/user/$UID_U "$@" 2>/dev/null; }
echo "$(t "RAM detectada: %s MB" "$RAM_MB")"

log "$(t "Perguntas (Enter = não, desliga)")"
KEEP=()
ask "$(t "Usa IMPRESSORA?")"          && KEEP+=(cups cups-browsed)
ask "$(t "Usa BLUETOOTH?")"           && KEEP+=(bluetooth)
ask "$(t "Usa modem 3G/4G/chip?")"    && KEEP+=(ModemManager)
ask "$(t "Usa login corporativo (AD/LDAP)?")" && KEEP+=(sssd)
ask "$(t "Usa agenda/contatos do GNOME (Evolution)?")" && KEEP_EVO=1 || KEEP_EVO=0
ask "$(t "Usa a busca de ARQUIVOS no menu (indexador)?")" && KEEP_IDX=1 || KEEP_IDX=0
ask "$(t "Quer manter ícones na área de trabalho?")" && KEEP_DING=1 || KEEP_DING=0
keep(){ [[ " ${KEEP[*]:-} " == *" $1 "* ]]; }

log "$(t "Pacotes")"
apt-get update -qq
apt-get install -y zram-tools preload papirus-icon-theme fonts-inter >/dev/null && echo ok

log "$(t "zram (swap comprimida na RAM)")"
PCT=50; [ "$RAM_MB" -le 4096 ] && PCT=75
printf 'ALGO=zstd\nCOMP_ALG=zstd\nPERCENT=%s\nPRIORITY=100\n' $PCT > /etc/default/zramswap
systemctl enable zramswap.service >/dev/null 2>&1; systemctl restart zramswap.service
zramctl

log "$(t "Kernel / memória")"
cat > /etc/sysctl.d/99-otimizacao.conf <<'EOF'
vm.swappiness=150
vm.vfs_cache_pressure=50
vm.page-cluster=0
vm.dirty_background_ratio=5
vm.dirty_ratio=10
EOF
sysctl --system >/dev/null && echo ok

log "$(t "Serviços")"
for s in cloud-init-local cloud-init-main cloud-init-network cloud-init cloud-config cloud-final \
         kdump-tools sysstat apport whoopsie avahi-daemon NetworkManager-wait-online \
         cups cups-browsed bluetooth ModemManager sssd; do
  keep "$s" && { echo "  $(t "mantido: %s" "$s")"; continue; }
  systemctl list-unit-files "$s.service" >/dev/null 2>&1 || continue
  systemctl disable --now "$s.service" >/dev/null 2>&1 && echo "  off: $s"
done
[ -d /etc/cloud ] && touch /etc/cloud/cloud-init.disabled
mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=100M\n' > /etc/systemd/journald.conf.d/size.conf

log "$(t "Serviços do usuário")"
if [ $KEEP_EVO = 0 ]; then
  for f in evolution-addressbook-factory evolution-calendar-factory evolution-source-registry; do
    URUN systemctl --user mask "$f.service"; done; echo "  Evolution off"
fi
if [ $KEEP_IDX = 0 ]; then
  for f in localsearch-3 localsearch-control-3 localsearch-writeback-3 tracker-miner-fs-3; do
    URUN systemctl --user mask --now "$f.service"; done; echo "  $(t "indexador off")"
fi

log "$(t "Visual: escuro roxo, Papirus, Inter, dock flutuante")"
I=org.gnome.desktop.interface
URUN gsettings set $I color-scheme prefer-dark
URUN gsettings set $I accent-color purple
URUN gsettings set $I gtk-theme Yaru-purple-dark
URUN gsettings set $I icon-theme Papirus-Dark
URUN gsettings set $I font-name 'Inter 11'
URUN gsettings set $I document-font-name 'Inter 11'
URUN gsettings set $I font-hinting slight
URUN gsettings set $I font-antialiasing rgba
URUN gsettings set $I clock-show-weekday true
URUN gsettings set $I show-battery-percentage true
URUN gsettings set org.gnome.desktop.wm.preferences titlebar-font 'Inter Bold 11'
URUN gsettings set org.gnome.desktop.wm.preferences button-layout 'appmenu:minimize,maximize,close'
D=org.gnome.shell.extensions.dash-to-dock
URUN gsettings set $D dock-position BOTTOM
URUN gsettings set $D extend-height false
URUN gsettings set $D dock-fixed false
URUN gsettings set $D autohide true
URUN gsettings set $D intellihide true
URUN gsettings set $D dash-max-icon-size 42
URUN gsettings set $D transparency-mode FIXED
URUN gsettings set $D background-opacity 0.35
URUN gsettings set $D custom-theme-shrink true
URUN gsettings set $D show-trash false
URUN gsettings set $D click-action minimize-or-previews
URUN gnome-extensions disable snapd-search-provider@canonical.com
URUN gnome-extensions disable web-search-provider@ubuntu.com
[ $KEEP_DING = 0 ] && URUN gnome-extensions disable ding@rastersoft.com
echo ok

log "$(t "Pronto! Reinicie o notebook.")"
echo "$(t "Para religar algo depois: sudo systemctl enable --now <serviço>  (ex.: bluetooth, cups)")"
