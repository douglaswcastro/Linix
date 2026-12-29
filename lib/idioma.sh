# shellcheck shell=bash
# Troca o idioma do sistema e da conta. Usado por scripts/sistema/idioma-*.sh.
# Teclado, user-dirs e pastas pessoais ficam como estão.

# Existe no sistema e não é C nem POSIX. O "locale -a" escreve UTF-8 como utf8.
idioma_existe() {
  case "$1" in ""|C|C.*|POSIX) return 1 ;; esac
  locale -a | grep -ixF -- "${1/[Uu][Tt][Ff]-8/utf8}" >/dev/null
}

# Avisa sobre arquivos do usuário que passam por cima do idioma do sistema.
# idioma_avisar_fixados [1]: com 1, a conta não aceitou a troca, e o LANG antigo do .pam_environment vale.
idioma_avisar_fixados() {
  local arquivo variaveis
  for arquivo in .profile .bashrc .zshrc .pam_environment; do
    variaveis="LC_ALL|LC_MESSAGES"
    if [ "$arquivo" != .pam_environment ] || [ "${1:-0}" = 1 ]; then variaveis="$variaveis|LANG|LANGUAGE"; fi
    if grep -Eqs "^[[:space:]]*(export[[:space:]]+)?($variaveis)(=|[[:space:]]+(DEFAULT|OVERRIDE)=)" "$HOME/$arquivo"; then
      aviso "O arquivo ~/%s fixa o idioma e pode impedir a troca. O Linix não mexeu nele." "$arquivo"
    fi
  done
  if [[ ${XDG_CURRENT_DESKTOP:-} == *KDE* ]]; then
    aviso "No KDE, o idioma escolhido nas Configurações do Sistema pode prevalecer."
  fi
}

# idioma_mudar ll_CC
idioma_mudar() {
  local novo="$1"
  [[ $novo =~ ^[a-z]{2}_[A-Z]{2}$ ]] || falhar "Idioma inválido: %s" "$novo"
  local utf8="$novo.UTF-8" pacotes

  apt_atualizar
  command -v check-language-support >/dev/null || apt_instalar language-selector-common
  pacotes="$(check-language-support -l "$novo")" || falhar "Não foi possível listar as traduções de %s." "$novo"
  # shellcheck disable=SC2086
  apt_instalar "language-pack-${novo%_*}" $pacotes

  if ! idioma_existe "$utf8"; then
    sudo locale-gen "$utf8"
    idioma_existe "$utf8" || falhar "O sistema não gerou o idioma %s." "$utf8"
  fi

  local efetivos tempo manter=0 nome valor formatos=() ajustes=()
  efetivos="$(env -u LC_ALL locale)" # o LC_ALL esconderia os formatos de verdade
  tempo="$(sed -n 's/^LC_TIME=//p' <<<"$efetivos" | tr -d '"')"
  idioma_existe "$tempo" || tempo="$utf8"
  for valor in $(sed -nE 's/^LC_(NUMERIC|TIME|MONETARY|PAPER|NAME|ADDRESS|TELEPHONE|MEASUREMENT|IDENTIFICATION)=//p' <<<"$efetivos" | tr -d '"'); do
    if [ "${valor%%.*}" != "$novo" ] && idioma_existe "$valor"; then
      perguntar "Usar também datas, moeda e medidas desse idioma?" || manter=1
      break
    fi
  done
  # Cada formato é gravado por extenso: o que só herdava do LANG mudaria junto com ele.
  for nome in NUMERIC TIME MONETARY PAPER NAME ADDRESS TELEPHONE MEASUREMENT IDENTIFICATION; do
    valor="$utf8"
    if [ $manter = 1 ]; then
      valor="$(sed -n "s/^LC_$nome=//p" <<<"$efetivos" | tr -d '"')"
      idioma_existe "$valor" || valor="$tempo"
    fi
    formatos+=("LC_$nome=$valor")
  done
  # Sem "=", o update-locale remove a variável.
  ajustes=("LANG=$utf8" "${formatos[@]}" LANGUAGE LC_ALL LC_MESSAGES LC_CTYPE LC_COLLATE)
  sudo update-locale "${ajustes[@]}"

  # A conta e o GNOME guardam a própria escolha, que vale mais que a do sistema.
  local conta conta_falhou=0
  conta="/org/freedesktop/Accounts/User$(id -u)"
  busctl call org.freedesktop.Accounts "$conta" org.freedesktop.Accounts.User SetLanguage s "$utf8" ||
    { conta_falhou=1; aviso "Não foi possível mudar o idioma da sua conta."; }
  # As duas chamadas abaixo igualam todos os formatos: só servem para quem quis os do idioma novo.
  if [ $manter = 0 ]; then
    busctl call org.freedesktop.Accounts "$conta" org.freedesktop.Accounts.User SetFormatsLocale s "$utf8" ||
      aviso "Não foi possível mudar os formatos da sua conta."
    gsettings set org.gnome.system.locale region "$utf8" || aviso "Não foi possível mudar os formatos no GNOME."
  fi

  idioma_avisar_fixados $conta_falhou
  if command -v flatpak >/dev/null; then
    sudo flatpak update --system -y || aviso "Os Flatpaks do sistema não foram atualizados."
    # Os do usuário escolhem as traduções pelo idioma desta sessão, que ainda é o antigo.
    env -u LC_ALL -u LC_MESSAGES LANG="$utf8" LANGUAGE="${novo%_*}" flatpak update --user -y || aviso "Os seus Flatpaks não foram atualizados."
  fi
  ok "Idioma configurado. Saia da sessão e entre de novo para ele valer."
}
