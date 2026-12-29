#!/usr/bin/env bash
# nome: EA app
# descricao: Loja da EA, executada com o Proton
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: test -f "$HOME/.local/share/applications/linix-ea-app.desktop"
# confirmar: Não é oficial no Linux e pode parar após atualizações da EA. Jogos com o anticheat da EA, como Battlefield e EA FC recentes, não funcionam. Instala também o Bottles.
# palavras: ea origin electronic arts battlefield sims

# O Flatpak do Bottles, que traz o umu-run, enxerga ~/Games/umu, mas não o /tmp.
EA_PASTA="$HOME/Games/umu"
EA_PREFIXO="$EA_PASTA/linix-ea-app"
EA_PROGRAMA="$EA_PREFIXO/drive_c/Program Files/Electronic Arts/EA Desktop"
EA_ABRIR="$HOME/.local/share/linix/ea-app"
EA_ATALHO="$HOME/.local/share/applications/linix-ea-app.desktop"
EA_ICONE="$HOME/.local/share/icons/hicolor/scalable/apps/linix-ea-app.svg"
# GE-Latest e não GE-Proton: este baixa o Proton para uma pasta fora do alcance do Flatpak.
EA_UMU=(--command=umu-run --env=PROTONPATH=GE-Latest --env=GAMEID=umu-default
  --env=PROTON_ENABLE_WAYLAND=0 --env="WINEPREFIX=$EA_PREFIXO")
EA_LIMITE=1800 # segundos; um instalador travado não pode prender a fila

ea_limpar() {
  rm -f "${EA_EXE:-}"
  if [ -n "${EA_PREFIXO_NOVO:-}" ]; then rm -rf "${EA_PREFIXO:?}"; fi
}

ea_criar_atalho() {
  mkdir -p "$(dirname "$EA_ICONE")" "$(dirname "$EA_ABRIR")" "$(dirname "$EA_ATALHO")"
  cp "$LINIX_RAIZ/dados/icones/linix-jogos-ea-app.svg" "$EA_ICONE"
  { printf '#!/usr/bin/env bash\n# Abre o EA app. Criado pelo Linix.\n'
    declare -p EA_PROGRAMA EA_UMU
    cat <<'ABRIR'
# Aberto pelo menu não há terminal: o erro também vai numa notificação.
avisar() {
  echo "$1" >&2
  if command -v notify-send >/dev/null; then notify-send "EA app" "$1"; fi
  exit 1
}
flatpak info com.usebottles.bottles >/dev/null 2>&1 ||
  avisar "O Bottles não está instalado. Instale o Bottles pelo Linix e abra o EA app de novo."
# O EA app se atualiza em pastas com o número da versão; usa a maior.
exe="$(find "$EA_PROGRAMA" -maxdepth 3 -name EALauncher.exe -path "$EA_PROGRAMA/[0-9]*" | sort -V | tail -n 1)"
[ -n "$exe" ] || exe="$(find "$EA_PROGRAMA" -maxdepth 3 -name EALauncher.exe | sort -V | tail -n 1)"
[ -n "$exe" ] || avisar "EA app não encontrado. Remova o EA app pelo Linix e instale de novo."
exec flatpak run "${EA_UMU[@]}" com.usebottles.bottles "$exe" "$@"
ABRIR
  } > "$EA_ABRIR"
  chmod 755 "$EA_ABRIR"
  # Por último: é o atalho que marca a instalação como concluída.
  printf '[Desktop Entry]\nType=Application\nName=EA app\nExec="%s"\nIcon=linix-ea-app\nCategories=Game;\nTerminal=false\n' \
    "$EA_ABRIR" > "$EA_ATALHO"
}

instalar() {
  local baixado="$LINIX_TMP/EAappInstaller.exe" assinatura="$LINIX_TMP/ea-assinatura.txt" codigo=0
  EA_EXE="" EA_PREFIXO_NOVO="" # o trap apaga o que estiver aqui: não podem vir do ambiente
  [ "$(id -u)" != 0 ] || falhar "Instale o EA app com o seu usuário, sem sudo."
  [ -n "${DISPLAY:-}" ] || falhar "O EA app precisa de uma sessão com tela para ser instalado."
  flatpak_instalar com.usebottles.bottles
  apt_instalar osslsigncode

  baixar https://origin-a.akamaihd.net/EA-Desktop-Client-Download/installer-releases/EAappInstaller.exe "$baixado"
  info "Conferindo a assinatura do instalador"
  LC_ALL=C osslsigncode verify -CAfile /etc/ssl/certs/ca-certificates.crt \
    -TSA-CAfile /etc/ssl/certs/ca-certificates.crt -in "$baixado" > "$assinatura" 2>&1 ||
    { cat "$assinatura"; falhar "A assinatura do instalador não é válida; nada foi executado."; }
  # Só o certificado de quem assinou, não os da cadeia nem os do carimbo de tempo.
  # O osslsigncode até a 2.8 escreve /O=Nome/; o mais novo, ,O=Nome\, com a vírgula escapada.
  sed -n "/Signer's certificate:/,/Subject:/p" "$assinatura" |
    grep -E '/O=Electronic Arts, Inc\./|[^\\],O=Electronic Arts\\, Inc\.,' >/dev/null ||
    falhar "O instalador não foi assinado pela Electronic Arts; nada foi executado."

  trap ea_limpar EXIT
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
  mkdir -p "$EA_PASTA"
  EA_EXE="$(mktemp --suffix=.exe "$EA_PASTA/EAappInstaller.XXXXXX")"
  cp "$baixado" "$EA_EXE"
  # Um prefixo que já existia pode ter jogos: nunca é apagado.
  [ -e "$EA_PREFIXO" ] || EA_PREFIXO_NOVO=1

  info "Instalando o EA app. O primeiro uso também baixa o Proton e pode demorar."
  timeout --foreground "$EA_LIMITE" flatpak run --die-with-parent "${EA_UMU[@]}" \
    com.usebottles.bottles "$EA_EXE" /S EAX_LAUNCH_CLIENT=0 || codigo=$?
  # 3 é o "concluído, reinicie" dos instaladores do Windows.
  case $codigo in
    0|3) ;;
    124) falhar "O instalador do EA app demorou demais (limite de $((EA_LIMITE / 60)) minutos) e foi interrompido." ;;
    *) falhar "O instalador do EA app falhou (código $codigo)." ;;
  esac
  [ -n "$(find "$EA_PROGRAMA" -maxdepth 3 -name EALauncher.exe 2>/dev/null)" ] ||
    falhar "O instalador terminou, mas o EA app não apareceu."

  ea_criar_atalho
  EA_PREFIXO_NOVO=""
}

remover() {
  rm -f "$EA_ATALHO" "$EA_ABRIR" "$EA_ICONE"
  [ -d "$EA_PREFIXO" ] || return 0
  info "O EA app e os jogos baixados ocupam $(du -sh "$EA_PREFIXO" | cut -f1) em $EA_PREFIXO"
  # Os jogos só saem com uma resposta de verdade: perguntar() diria "sim" sozinho com LINIX_SIM=1.
  if [ "${LINIX_SIM:-0}" != 1 ] && [ -t 0 ] && perguntar "Apagar também o EA app e os jogos baixados?"; then
    rm -rf "${EA_PREFIXO:?}"
  else
    info "Jogos preservados em $EA_PREFIXO. Instalar de novo aproveita essa pasta."
    info "Para apagar à mão: rm -rf \"$EA_PREFIXO\""
  fi
}
