# shellcheck shell=bash
# Lojas de Windows executadas com o Proton (umu-run), que vem no Flatpak do Bottles.
# Antes de carregar este arquivo, o script do item define:
#   PROTON_ID        nome do item; dá nome ao prefixo, ao atalho e ao ícone
#   PROTON_NOME      nome mostrado
#   PROTON_LOJA      STORE do Proton, que liga os ajustes daquela loja
#   PROTON_PROGRAMA  o que abrir, relativo ao prefixo

# O Flatpak do Bottles enxerga ~/Games/umu, mas não o /tmp.
PROTON_PASTA="$HOME/Games/umu"
PROTON_PREFIXO="$PROTON_PASTA/linix-$PROTON_ID"
PROTON_ABRIR="$HOME/.local/share/linix/$PROTON_ID"
PROTON_ATALHO="$HOME/.local/share/applications/linix-$PROTON_ID.desktop"
PROTON_ICONE="$HOME/.local/share/icons/hicolor/scalable/apps/linix-$PROTON_ID.svg"
# GE-Latest e não GE-Proton: este baixa o Proton para uma pasta fora do alcance do Flatpak.
PROTON_UMU=(--command=umu-run --env=PROTONPATH=GE-Latest --env=GAMEID=umu-default --env="STORE=$PROTON_LOJA"
  --env=PROTON_ENABLE_WAYLAND=0 --env="WINEPREFIX=$PROTON_PREFIXO")
PROTON_RODAR=(flatpak run --die-with-parent "${PROTON_UMU[@]}" com.usebottles.bottles)
PROTON_LIMITE=${LINIX_PROTON_LIMITE:-1800} # segundos; um instalador travado não pode prender a fila
# O trap apaga o que estiver aqui: não podem vir do ambiente.
PROTON_EXE="" PROTON_PREFIXO_NOVO="" PROTON_PID=""

# Caminho do programa a abrir, ou nada. Também vai para dentro do atalho; o item pode redefinir.
proton_achar() {
  if [ -f "$PROTON_PREFIXO/$PROTON_PROGRAMA" ]; then printf '%s\n' "$PROTON_PREFIXO/$PROTON_PROGRAMA"; fi
}

proton_preparar() {
  [ "$(id -u)" != 0 ] || falhar "Instale o %s com o seu usuário, sem sudo." "$PROTON_NOME"
  [ -n "${DISPLAY:-}" ] || falhar "O %s precisa de uma sessão com tela para ser instalado." "$PROTON_NOME"
  [ -z "$(proton_processos)" ] || falhar "Feche o %s e os jogos dele antes de instalar." "$PROTON_NOME"
  flatpak_instalar com.usebottles.bottles
  apt_instalar osslsigncode
}

# proton_conferir arquivo empresa [certificados]: só passa se a assinatura vale e é daquela empresa.
proton_conferir() {
  local ca="${3:-/etc/ssl/certs/ca-certificates.crt}" saida="$LINIX_TMP/$PROTON_ID-assinatura.txt" antigo novo
  info "Conferindo a assinatura do instalador"
  LC_ALL=C osslsigncode verify -CAfile "$ca" -TSA-CAfile "$ca" -in "$1" > "$saida" 2>&1 ||
    { cat "$saida"; falhar "A assinatura do instalador não é válida; nada foi executado."; }
  # Só o primeiro bloco, o de quem assinou. Depois dele vêm textos escolhidos pelo assinante, que
  # podem imitar outro "Signer's certificate:".
  # O osslsigncode até a 2.8 escreve /O=Nome/; o mais novo, ,O=Nome, com as vírgulas escapadas.
  antigo="$(printf '%s' "$2" | sed 's/[.[\*^$()+?{}|]/\\&/g')"
  novo="${antigo//,/\\\\,}"
  sed -n "/^Signer's certificate:/,/Subject:/{p;/Subject:/q}" "$saida" |
    grep -E "/O=$antigo(/|\$)|(Subject: |[^\\\\],)O=$novo(,|\$)" >/dev/null ||
    falhar "O instalador não foi assinado por %s; nada foi executado." "$2"
}

# PIDs desta instalação. O Proton roda fora da árvore do "flatpak run" (quem o cria é o
# flatpak-portal), então são reconhecidos pelo prefixo exato no ambiente, nunca pelo nome.
proton_processos() {
  local base pasta filtro=()
  for base in "$PROTON_PREFIXO" "$(readlink -m "$PROTON_PREFIXO")"; do
    for pasta in "$base" "$base/" "$base/pfx" "$base/pfx/"; do
      filtro+=(-e "WINEPREFIX=$pasta" -e "STEAM_COMPAT_DATA_PATH=$pasta")
    done
  done
  { grep -szlxF "${filtro[@]}" /proc/[0-9]*/environ || true; } | cut -d/ -f3
}

# Pede para sair (TERM, para o Wine gravar o registro) e, depois de 10 s, obriga.
proton_encerrar() {
  local n sinal pids
  for ((n = 0; n < 30; n++)); do
    mapfile -t pids < <(proton_processos)
    [ ${#pids[@]} -gt 0 ] || break
    sinal=TERM; [ $n -lt 20 ] || sinal=KILL
    kill -s $sinal "${pids[@]}" 2>/dev/null || true
    sleep 0.5
  done
  [ -n "$PROTON_PID" ] || return 0
  kill "$PROTON_PID" 2>/dev/null || true
  for ((n = 0; n < 20; n++)); do
    kill -0 "$PROTON_PID" 2>/dev/null || break
    sleep 0.5
  done
  kill -KILL "$PROTON_PID" 2>/dev/null || true
  wait "$PROTON_PID" 2>/dev/null || true
  PROTON_PID=""
}

proton_limpar() {
  local codigo=$?
  trap '' HUP INT TERM # um segundo Ctrl+C não interrompe a limpeza
  if [ "$codigo" != 0 ]; then proton_encerrar; fi
  rm -f "$PROTON_EXE"
  if [ -n "$PROTON_PREFIXO_NOVO" ]; then rm -rf "${PROTON_PREFIXO:?}"; fi
}

# proton_copiar instalador: deixa a cópia ao alcance do Flatpak, em PROTON_EXE, e arma a limpeza.
proton_copiar() {
  trap proton_limpar EXIT
  trap 'exit 129' HUP
  trap 'exit 130' INT
  trap 'exit 143' TERM
  mkdir -p "$PROTON_PASTA"
  PROTON_EXE="$(mktemp --suffix=.exe "$PROTON_PASTA/$PROTON_ID-instalador.XXXXXX")"
  cp "$1" "$PROTON_EXE"
  # Um prefixo que já existia pode ter jogos: nunca é apagado.
  [ -e "$PROTON_PREFIXO" ] || PROTON_PREFIXO_NOVO=1
}

# proton_executar instalador argumentos...: roda até o fim e deixa o código em PROTON_CODIGO.
proton_executar() {
  proton_copiar "$1"; shift
  PROTON_CODIGO=0
  info "Instalando o %s. O primeiro uso também baixa o Proton e pode demorar." "$PROTON_NOME"
  timeout --foreground "$PROTON_LIMITE" "${PROTON_RODAR[@]}" "$PROTON_EXE" "$@" || PROTON_CODIGO=$?
}

# Há loja que abre o cliente no fim e não devolve o controle: o limite não apaga o que ficou pronto.
proton_pronto_no_limite() {
  [ "$PROTON_CODIGO" = 124 ] && [ -n "$(proton_achar)" ] || return 1
  aviso "O tempo acabou, mas o %s está instalado. Fechando o instalador." "$PROTON_NOME"
  proton_encerrar
}

proton_falhou() {
  [ "$1" != 124 ] ||
    falhar "O instalador do %s demorou demais (limite de %s minutos) e foi interrompido." "$PROTON_NOME" "$((PROTON_LIMITE / 60))"
  falhar "O instalador do %s falhou (código %s)." "$PROTON_NOME" "$1"
}

# Ícone, comando para abrir e, por último, o atalho, que marca a instalação como concluída.
proton_atalho() {
  [ -n "$(proton_achar)" ] || falhar "O instalador terminou, mas o %s não apareceu." "$PROTON_NOME"
  mkdir -p "$(dirname "$PROTON_ICONE")" "$(dirname "$PROTON_ABRIR")" "$(dirname "$PROTON_ATALHO")"
  cp "$LINIX_RAIZ/dados/icones/linix-jogos-$PROTON_ID.svg" "$PROTON_ICONE"
  # O atalho roda sem a lib: os avisos são gravados já no idioma da instalação.
  local PROTON_SEM_BOTTLES PROTON_SEM_PROGRAMA
  PROTON_SEM_BOTTLES="$(t "O Bottles não está instalado. Instale o Bottles pelo Linix e abra o %s de novo." "$PROTON_NOME")"
  PROTON_SEM_PROGRAMA="$(t "%s não encontrado. Remova o %s pelo Linix e instale de novo." "$PROTON_NOME" "$PROTON_NOME")"
  { printf '#!/usr/bin/env bash\n# Abre o %s. Criado pelo Linix.\n' "$PROTON_NOME"
    declare -p PROTON_NOME PROTON_PREFIXO PROTON_PROGRAMA PROTON_UMU
    declare -p PROTON_SEM_BOTTLES PROTON_SEM_PROGRAMA
    declare -f proton_achar
    cat <<'ABRIR'
# Aberto pelo menu não há terminal: o erro também vai numa notificação.
avisar() {
  echo "$1" >&2
  if command -v notify-send >/dev/null; then notify-send "$PROTON_NOME" "$1"; fi
  exit 1
}
flatpak info com.usebottles.bottles >/dev/null 2>&1 ||
  avisar "$PROTON_SEM_BOTTLES"
exe="$(proton_achar)"
[ -n "$exe" ] || avisar "$PROTON_SEM_PROGRAMA"
exec flatpak run "${PROTON_UMU[@]}" com.usebottles.bottles "$exe" "$@"
ABRIR
  } > "$PROTON_ABRIR"
  chmod 755 "$PROTON_ABRIR"
  printf '[Desktop Entry]\nType=Application\nName=%s\nExec="%s"\nIcon=linix-%s\nCategories=Game;\nTerminal=false\n' \
    "$PROTON_NOME" "$PROTON_ABRIR" "$PROTON_ID" > "$PROTON_ATALHO"
  PROTON_PREFIXO_NOVO=""
}

proton_remover() {
  rm -f "$PROTON_ATALHO" "$PROTON_ABRIR" "$PROTON_ICONE"
  [ -d "$PROTON_PREFIXO" ] || return 0
  info "O %s e os jogos baixados ocupam %s em %s" "$PROTON_NOME" "$(du -sh "$PROTON_PREFIXO" | cut -f1)" "$PROTON_PREFIXO"
  # Os jogos só saem com uma resposta de verdade: perguntar() diria "sim" sozinho com LINIX_SIM=1.
  if [ "${LINIX_SIM:-0}" != 1 ] && [ -t 0 ] && perguntar "Apagar também o %s e os jogos baixados?" "$PROTON_NOME"; then
    if [ -z "$(proton_processos)" ]; then
      rm -rf "${PROTON_PREFIXO:?}"
      return 0
    fi
    aviso "O %s está aberto. Feche-o e os jogos dele antes de apagar a pasta; nada foi fechado." "$PROTON_NOME"
  fi
  info "Jogos preservados em %s. Instalar de novo aproveita essa pasta." "$PROTON_PREFIXO"
  info 'Para apagar à mão: rm -rf "%s"' "$PROTON_PREFIXO"
}
