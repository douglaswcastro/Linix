# shellcheck shell=bash
# Guarda o estado do sistema antes da "Otimização completa" e sabe voltar a ele.
# As listas saem do próprio otimizar-ubuntu-geral.sh, para nunca ficarem defasadas.

OTIM_SCRIPT="$LINIX_RAIZ/otimizar-ubuntu-geral.sh"
OTIM_ESTADO="${XDG_STATE_HOME:-$HOME/.local/state}/linix/otimizacao"
OTIM_ARQUIVOS=(/etc/default/zramswap /etc/sysctl.d/99-otimizacao.conf /etc/cloud/cloud-init.disabled
               /etc/systemd/journald.conf.d/size.conf)

otim_servicos() {
  sed -n '/^for s in /,/; do$/p' "$OTIM_SCRIPT" | sed 's/^for s in //; s/; do$//; s/\\$//' | xargs -n 1
}
otim_servicos_usuario() { sed -nE 's/^ *for f in (.*); do$/\1/p' "$OTIM_SCRIPT" | xargs -n 1; }
otim_pacotes() { sed -nE 's/^apt-get install -y ([a-z0-9 -]+) >.*/\1/p' "$OTIM_SCRIPT" | xargs -n 1; }
# "esquema chave" por linha
otim_ajustes() {
  local i d
  i="$(sed -n 's/^I=//p' "$OTIM_SCRIPT")"; d="$(sed -n 's/^D=//p' "$OTIM_SCRIPT")"
  sed -nE 's/^URUN gsettings set ([^ ]+) ([^ ]+) .*/\1 \2/p' "$OTIM_SCRIPT" | sed "s/^\\\$I /$i /; s/^\\\$D /$d /"
  echo "org.gnome.shell enabled-extensions"
  echo "org.gnome.shell disabled-extensions"
}

# Só guarda na primeira vez: repetir a otimização não pode apagar o estado original.
otim_salvar() {
  if [ -e "$OTIM_ESTADO/completo" ]; then info "O estado original já está guardado."; return 0; fi
  local s e c v p a
  rm -rf "$OTIM_ESTADO"; mkdir -p "$OTIM_ESTADO/arquivos"
  for s in $(otim_servicos); do
    e="$(systemctl is-enabled "$s.service" 2>/dev/null || true)"
    case "$e" in enabled|disabled) echo "$s $e $(systemctl is-active "$s.service" || true)" ;; esac
  done > "$OTIM_ESTADO/servicos"
  for s in $(otim_servicos_usuario); do
    e="$(systemctl --user is-enabled "$s.service" 2>/dev/null || true)"
    if [ -n "$e" ] && [ "$e" != masked ] && [ "$e" != not-found ]; then echo "$s"; fi
  done > "$OTIM_ESTADO/servicos-usuario"
  otim_ajustes | while read -r e c; do
    if v="$(gsettings get "$e" "$c" 2>/dev/null)"; then printf '%s\t%s\t%s\n' "$e" "$c" "$v"; fi
  done > "$OTIM_ESTADO/ajustes"
  for p in $(otim_pacotes); do apt_instalado "$p" || echo "$p"; done > "$OTIM_ESTADO/pacotes-novos"
  for a in "${OTIM_ARQUIVOS[@]}"; do
    if [ -e "$a" ]; then cp "$a" "$OTIM_ESTADO/arquivos/$(basename "$a")"; fi
  done
  touch "$OTIM_ESTADO/completo"
  ok "Estado atual guardado. Para voltar: Sistema > Desfazer otimização."
}

otim_religar() { # nome: liga no boot e, se não for da fase de inicialização, agora também
  sudo systemctl enable "$1.service" || { aviso "Não foi possível religar %s" "$1"; return 0; }
  case "$1" in cloud-*|kdump-tools|NetworkManager-wait-online) return 0 ;; esac
  [ "$2" != active ] || sudo systemctl start "$1.service" || aviso "%s volta no próximo início" "$1"
}

otim_desfazer() {
  local registro=1 s e a c v novos=()
  if [ ! -e "$OTIM_ESTADO/completo" ]; then
    registro=0
    aviso "Não há registro de como o sistema estava antes da otimização."
    perguntar "Voltar serviços e visual aos padrões do Ubuntu?" || falhar "Nada foi alterado."
  fi

  info "Arquivos de configuração"
  for a in "${OTIM_ARQUIVOS[@]}"; do
    if [ $registro = 1 ] && [ -e "$OTIM_ESTADO/arquivos/$(basename "$a")" ]; then
      sudo install -D -m 644 "$OTIM_ESTADO/arquivos/$(basename "$a")" "$a"
    elif [ "$a" != /etc/default/zramswap ] || [ $registro = 1 ]; then
      sudo rm -f "$a"
    fi
  done

  info "Serviços do sistema"
  if [ $registro = 1 ]; then
    while read -r s e a; do
      if [ "$e" = enabled ]; then otim_religar "$s" "$a"; fi
    done < "$OTIM_ESTADO/servicos"
  else
    for s in $(otim_servicos); do
      if [ "$(systemctl is-enabled "$s.service" 2>/dev/null || true)" = disabled ]; then
        sudo systemctl preset "$s.service" || aviso "Não foi possível religar %s" "$s"
      fi
    done
  fi

  info "Serviços do usuário"
  for s in $(if [ $registro = 1 ]; then cat "$OTIM_ESTADO/servicos-usuario"; else otim_servicos_usuario; fi); do
    systemctl --user unmask "$s.service" 2>/dev/null || true
  done

  info "Visual"
  if [ $registro = 1 ]; then
    while IFS=$'\t' read -r e c v; do gset "$e" "$c" "$v"; done < "$OTIM_ESTADO/ajustes"
  else
    otim_ajustes | while read -r e c; do gsettings reset "$e" "$c" 2>/dev/null || true; done
  fi

  if [ $registro = 1 ]; then
    for s in $(cat "$OTIM_ESTADO/pacotes-novos"); do if apt_instalado "$s"; then novos+=("$s"); fi; done
    if [ ${#novos[@]} -gt 0 ]; then
      info "Pacotes que a otimização instalou"
      apt_remover "${novos[@]}" || aviso "Pacotes mantidos: %s" "${novos[*]}"
    fi
    rm -rf "$OTIM_ESTADO"
  fi
  ok "Pronto. Reinicie para concluir."
}
