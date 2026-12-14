# shellcheck shell=bash
# Funções compartilhadas pelos scripts do catálogo.

info()  { printf '\e[1;96m::\e[0m %s\n' "$*"; }
ok()    { printf '\e[1;32m✔\e[0m %s\n' "$*"; }
aviso() { printf '\e[1;33m!\e[0m %s\n' "$*"; }
erro()  { printf '\e[1;31m✖\e[0m %s\n' "$*" >&2; }
falhar() { erro "$*"; exit 1; }

# perguntar "Texto?" -> 0 se sim. Com LINIX_SIM=1 responde sim sozinho.
perguntar() {
  [ "${LINIX_SIM:-0}" = 1 ] && return 0
  local r
  read -rp "$1 [s/N] " r || return 1
  [[ $r =~ ^[sSyY] ]]
}

# meta chave -> valor no cabeçalho do script em execução
meta() {
  sed -n '/^#/!q; s/^# *'"$1"': *//p' "$LINIX_SCRIPT" | head -n 1
}

# Espera outro apt/dpkg terminar em vez de apagar os arquivos de trava.
# Com LINIX_SIM=1, o debconf também não pode parar para perguntar.
apt_() {
  local sem_perguntas=()
  if [ "${LINIX_SIM:-0}" = 1 ]; then sem_perguntas=(env DEBIAN_FRONTEND=noninteractive); fi
  sudo "${sem_perguntas[@]}" apt-get -o DPkg::Lock::Timeout=300 "$@"
}

# Atualiza a lista de pacotes uma única vez por execução.
apt_atualizar() {
  if [ "${1:-}" != --forcar ] && [ -e "$LINIX_TMP/apt-atualizado" ]; then return 0; fi
  info "Atualizando a lista de pacotes"
  # Um repositório de terceiros fora do ar não pode impedir todo o resto.
  apt_ update || aviso "Nem todos os repositórios responderam; seguindo com os disponíveis."
  touch "$LINIX_TMP/apt-atualizado"
}

apt_instalar() { apt_atualizar; apt_ install -y "$@"; }

# Sem -y de propósito: o apt mostra o que mais sairia junto e pede confirmação.
apt_remover() {
  if [ "${LINIX_SIM:-0}" = 1 ]; then apt_ remove -y "$@"; else apt_ remove "$@"; fi
}

apt_existe() { LC_ALL=C apt-cache policy "$1" 2>/dev/null | grep -E '^  Candidate: [^(]' >/dev/null; }
apt_instalado() { [ "$(dpkg-query -W -f='${db:Status-Status}' "$1" 2>/dev/null)" = installed ]; }

ativar_i386() {
  dpkg --print-foreign-architectures | grep -x i386 >/dev/null && return 0
  info "Ativando a arquitetura i386"
  sudo dpkg --add-architecture i386
  apt_atualizar --forcar
}

flatpak_preparar() {
  command -v flatpak >/dev/null || apt_instalar flatpak
  sudo flatpak remote-add --system --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
}
flatpak_instalar() { flatpak_preparar; sudo flatpak install --system -y flathub "$@"; }
flatpak_remover() {
  local id
  for id in "$@"; do
    if flatpak info --user "$id" >/dev/null 2>&1; then
      flatpak uninstall --user -y "$id"
    else
      sudo flatpak uninstall --system -y "$id"
    fi
  done
}

snap_instalar() { command -v snap >/dev/null || apt_instalar snapd; sudo snap install "$@"; }
snap_remover() { sudo snap remove "$1"; }

baixar() { info "Baixando $1"; curl -fL --retry 3 --progress-bar -o "$2" "$1"; }

# github_localizar dono/repo -> define GH_ARQUIVO com o .deb da última release para esta máquina.
# Lê o SHA256SUMS.txt da release em vez da API, que limita a 60 consultas por hora.
github_localizar() {
  local arq
  case "$(dpkg --print-architecture)" in
    amd64) arq=x86_64 ;;
    arm64) arq=aarch64 ;;
    *) falhar "Não há pacote para esta arquitetura." ;;
  esac
  curl -fsSL --retry 3 -o "$LINIX_TMP/github.sums" "https://github.com/$1/releases/latest/download/SHA256SUMS.txt" ||
    falhar "Não foi possível consultar a última versão de $1."
  GH_ARQUIVO="$(sed -nE "s/^[0-9a-f]{64} [ *]([A-Za-z0-9._+-]+-[0-9][A-Za-z0-9._+-]*-linux-$arq\.deb)\$/\1/p" "$LINIX_TMP/github.sums" | sed -n 1p)"
  [ -n "$GH_ARQUIVO" ] || falhar "A última versão de $1 não traz um .deb para $arq."
}

# github_instalar dono/repo: baixa, confere o SHA-256 e instala.
github_instalar() {
  github_localizar "$1"
  baixar "https://github.com/$1/releases/latest/download/$GH_ARQUIVO" "$LINIX_TMP/$GH_ARQUIVO"
  info "Conferindo o arquivo baixado"
  ( cd "$LINIX_TMP" && grep -F -- "$GH_ARQUIVO" github.sums | grep -E '\.deb$' | sha256sum -c - ) ||
    falhar "O arquivo baixado não confere com o original."
  chmod 755 "$LINIX_TMP"
  apt_instalar "$LINIX_TMP/$GH_ARQUIVO"
  rm -f "$LINIX_TMP/$GH_ARQUIVO"
}

# Codinome do Ubuntu de base (funciona também em Mint, Zorin, Pop...)
codinome() { ( . /etc/os-release; echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}" ); }
url_existe() { curl -fsIL -o /dev/null "$1"; }

# repo_apt nome url_da_chave "linha do repositório, com @CHAVE@ no signed-by"
repo_apt() {
  local chave="/etc/apt/keyrings/$1.gpg"
  command -v gpg >/dev/null || apt_instalar gnupg
  baixar "$2" "$LINIX_TMP/$1.chave"
  if grep -q 'BEGIN PGP' "$LINIX_TMP/$1.chave"; then
    gpg --batch --yes --dearmor -o "$LINIX_TMP/$1.gpg" "$LINIX_TMP/$1.chave"
  else
    cp "$LINIX_TMP/$1.chave" "$LINIX_TMP/$1.gpg"
  fi
  sudo install -D -m 644 "$LINIX_TMP/$1.gpg" "$chave"
  echo "${3//@CHAVE@/$chave}" | sudo tee "/etc/apt/sources.list.d/$1.list" >/dev/null
  apt_atualizar --forcar
}
repo_apt_remover() { sudo rm -f "/etc/apt/sources.list.d/$1.list" "/etc/apt/keyrings/$1.gpg"; }

# gset esquema chave valor: ignora chaves que não existem nesta versão do GNOME
gset() {
  if gsettings writable "$1" "$2" >/dev/null 2>&1; then
    gsettings set "$1" "$2" "$3"
  else
    aviso "Configuração indisponível aqui: $1 $2"
  fi
}

clonar() { info "Clonando $1"; git clone --depth 1 "$1" "$2"; }

# Implementação padrão, guiada pelo cabeçalho. Scripts podem redefinir.
instalar() {
  local a f s g feito=0
  a="$(meta apt)"; f="$(meta flatpak)"; s="$(meta snap)"; g="$(meta github)"
  # shellcheck disable=SC2086
  { if [ -n "$a" ]; then apt_instalar $a; feito=1; fi
    if [ -n "$f" ]; then flatpak_instalar $f; feito=1; fi
    if [ -n "$s" ]; then snap_instalar $s; feito=1; fi
    if [ -n "$g" ]; then github_instalar "${g% *}"; feito=1; fi; }
  [ $feito = 1 ] || falhar "Este script não define como instalar."
}
remover() {
  local a f s g feito=0
  a="$(meta apt)"; f="$(meta flatpak)"; s="$(meta snap)"; g="$(meta github)"
  # shellcheck disable=SC2086
  { if [ -n "$a" ]; then apt_remover $a; feito=1; fi
    if [ -n "$f" ]; then flatpak_remover $f; feito=1; fi
    if [ -n "$s" ]; then snap_remover $s; feito=1; fi
    if [ -n "$g" ]; then apt_remover "${g#* }"; feito=1; fi; }
  [ $feito = 1 ] || falhar "Este script não define como remover."
}
