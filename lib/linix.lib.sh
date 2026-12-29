# shellcheck shell=bash
# Funções compartilhadas pelos scripts do catálogo.

# Traduções do terminal. LINIX_IDIOMA vem do linix.sh; o português é a origem e a chave.
# O caminho é absoluto porque os scripts trocam de pasta antes de mostrar mensagens.
_LINIX_IDIOMAS="${BASH_SOURCE[0]}"
[[ $_LINIX_IDIOMAS = /* ]] || _LINIX_IDIOMAS="$PWD/$_LINIX_IDIOMAS"
_LINIX_IDIOMAS="${_LINIX_IDIOMAS%/*}/../dados/idiomas"
_LINIX_CARREGADO=""
declare -gA _LINIX_TRADUCOES=()

# No TSV, "\n" é quebra de linha e "\\" é uma barra invertida. Resultado em REPLY.
_linix_desescapar() {
  REPLY="${1//'\\'/$'\1'}"
  REPLY="${REPLY//'\n'/$'\n'}"
  REPLY="${REPLY//$'\1'/'\'}"
}

# Lê terminal.tsv na primeira mensagem; em português não lê nada.
_linix_carregar() {
  local linha="" chave arquivo REPLY
  case "${LINIX_IDIOMA:-}" in en|es) ;; *) return 0 ;; esac
  [ "$_LINIX_CARREGADO" != "$LINIX_IDIOMA" ] || return 0
  _LINIX_CARREGADO="$LINIX_IDIOMA"
  _LINIX_TRADUCOES=()
  arquivo="$_LINIX_IDIOMAS/$LINIX_IDIOMA/terminal.tsv"
  [ -r "$arquivo" ] || return 0
  while IFS= read -r linha || [ -n "$linha" ]; do
    [[ $linha == [!#]*$'\t'?* ]] || continue
    _linix_desescapar "${linha%%$'\t'*}"; chave="$REPLY"
    _linix_desescapar "${linha#*$'\t'}"; _LINIX_TRADUCOES[$chave]="$REPLY"
  done < "$arquivo"
}

# _linix_t texto [valores]: deixa em REPLY. Só com valores o texto é formato do printf (%s e %%).
_linix_t() {
  _linix_carregar
  REPLY="${1-}"
  case "${LINIX_IDIOMA:-}" in en|es) [ -z "$REPLY" ] || REPLY="${_LINIX_TRADUCOES[$REPLY]-$REPLY}" ;; esac
  if [ $# -gt 1 ]; then
    # shellcheck disable=SC2059
    printf -v REPLY -- "$REPLY" "${@:2}"
  fi
}

# t texto [valores]: o texto traduzido, sem quebra de linha no fim. Para usar em "$(t ...)".
t() { local REPLY; _linix_t "$@"; printf '%s' "$REPLY"; }

info()  { local REPLY; _linix_t "$@"; printf '\e[1;96m::\e[0m %s\n' "$REPLY"; }
ok()    { local REPLY; _linix_t "$@"; printf '\e[1;32m✔\e[0m %s\n' "$REPLY"; }
aviso() { local REPLY; _linix_t "$@"; printf '\e[1;33m!\e[0m %s\n' "$REPLY"; }
erro()  { local REPLY; _linix_t "$@"; printf '\e[1;31m✖\e[0m %s\n' "$REPLY" >&2; }
falhar() { erro "$@"; exit 1; }

# perguntar "Texto?" [valores] -> 0 se sim. Com LINIX_SIM=1 responde sim sozinho.
perguntar() {
  [ "${LINIX_SIM:-0}" = 1 ] && return 0
  local r REPLY opcoes="[s/N]"
  [ "${LINIX_IDIOMA:-}" != en ] || opcoes="[y/N]"
  _linix_t "$@"
  read -rp "$REPLY $opcoes " r || return 1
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

baixar() { info "Baixando %s" "$1"; curl -fL --retry 3 --progress-bar -o "$2" "$1"; }

# path_local [pasta]: põe ~/.local/bin, ou outra pasta de ~, no PATH dos terminais novos. O Ubuntu só faz
# isso no ~/.profile, que o zsh não lê e que o bash só lê ao entrar na sessão.
path_local() {
  local rc pasta="${1:-.local/bin}"
  for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    [ -e "$rc" ] || [ "${SHELL##*/}rc" = "${rc##*/.}" ] || continue
    if grep -qF "# Linix: ~/$pasta" "$rc" 2>/dev/null; then continue; fi
    cat >> "$rc" <<RC

# Linix: ~/$pasta no PATH
case ":\$PATH:" in *":\$HOME/$pasta:"*) ;; *) export PATH="\$HOME/$pasta:\$PATH" ;; esac
RC
  done
}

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
    falhar "Não foi possível consultar a última versão de %s." "$1"
  GH_ARQUIVO="$(sed -nE "s/^[0-9a-f]{64} [ *]([A-Za-z0-9._+-]+-[0-9][A-Za-z0-9._+-]*-linux-$arq\.deb)\$/\1/p" "$LINIX_TMP/github.sums" | sed -n 1p)"
  [ -n "$GH_ARQUIVO" ] || falhar "A última versão de %s não traz um .deb para %s." "$1" "$arq"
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
    aviso "Configuração indisponível aqui: %s %s" "$1" "$2"
  fi
}

# Coloca o tema instalado em uso, na variante do modo atual: usar_tema gtk-theme Nome-Light Nome-Dark
usar_tema() {
  local modo; modo="$(gsettings get org.gnome.desktop.interface color-scheme 2>/dev/null || true)"
  if [ "$modo" = "'prefer-dark'" ]; then gset org.gnome.desktop.interface "$1" "$3"
  else gset org.gnome.desktop.interface "$1" "$2"; fi
}
# Volta ao padrão só se o tema em uso for o que está saindo: largar_tema gtk-theme Nome
largar_tema() {
  case "$(gsettings get org.gnome.desktop.interface "$1" 2>/dev/null || true)" in
    "'$2'"|"'$2-"*) gsettings reset org.gnome.desktop.interface "$1" ;;
  esac
}
# tema_do_github dono/repo instalador [opções]: baixa e roda o instalador do próprio tema, sem sudo
tema_do_github() {
  apt_instalar git sassc libglib2.0-dev-bin libxml2-utils
  mkdir -p "$HOME/.themes" "$HOME/.local/share/icons"
  clonar "https://github.com/$1" "$LINIX_TMP/tema"
  ( cd "$LINIX_TMP/tema" && bash "$2" "${@:3}" )
  rm -rf "$LINIX_TMP/tema"
}

# Extensões do GNOME, do site oficial. Ficam na pasta do usuário, sem sudo.
EXTENSOES="${HOME:-}/.local/share/gnome-shell/extensions"
# extensao_marcar ligar|desligar uuid: edita as listas, porque o GNOME só conhece a extensão no próximo login
extensao_marcar() {
  python3 - "$@" <<'PY'
import sys
from gi.repository import Gio
acao, uuid = sys.argv[1:]
shell = Gio.Settings.new("org.gnome.shell")
for chave, quer in (("enabled-extensions", acao == "ligar"), ("disabled-extensions", False)):
    lista = [u for u in shell.get_strv(chave) if u != uuid] + [uuid] * quer
    if lista != shell.get_strv(chave):
        shell.set_strv(chave, lista)
if acao == "ligar":
    shell.set_boolean("disable-user-extensions", False)
Gio.Settings.sync()
PY
}
extensao_instalar() {
  local v url
  command -v gnome-extensions >/dev/null || falhar "As extensões só funcionam no GNOME."
  v="$(gnome-shell --version | grep -oE '[0-9]+' | sed -n 1p)"
  curl -fsSL --retry 3 -o "$LINIX_TMP/extensao.json" \
    "https://extensions.gnome.org/extension-info/?uuid=$1&shell_version=$v" || falhar "O site de extensões não respondeu."
  url="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get("download_url", ""))' "$LINIX_TMP/extensao.json")"
  [ -n "$url" ] || falhar "Esta extensão ainda não tem versão para o GNOME %s." "$v"
  baixar "https://extensions.gnome.org$url" "$LINIX_TMP/extensao.zip"
  gnome-extensions install --force "$LINIX_TMP/extensao.zip"
  extensao_marcar ligar "$1"
  info "Saia da sessão e entre de novo para a extensão aparecer."
}
extensao_remover() {
  extensao_marcar desligar "$1"
  rm -rf "${EXTENSOES:?}/${1:?}"
}

clonar() { info "Clonando %s" "$1"; git clone --depth 1 "$1" "$2"; }

# Implementação padrão, guiada pelo cabeçalho. Scripts podem redefinir.
instalar() {
  local a f s g e feito=0
  a="$(meta apt)"; f="$(meta flatpak)"; s="$(meta snap)"; g="$(meta github)"; e="$(meta extensao)"
  # shellcheck disable=SC2086
  { if [ -n "$a" ]; then apt_instalar $a; feito=1; fi
    if [ -n "$f" ]; then flatpak_instalar $f; feito=1; fi
    if [ -n "$s" ]; then snap_instalar $s; feito=1; fi
    if [ -n "$g" ]; then github_instalar "${g% *}"; feito=1; fi
    if [ -n "$e" ]; then extensao_instalar "$e"; feito=1; fi; }
  [ $feito = 1 ] || falhar "Este script não define como instalar."
}
remover() {
  local a f s g e feito=0
  e="$(meta extensao)"
  # Os pacotes que uma extensão usa podem servir a outros programas, então ficam.
  if [ -n "$e" ]; then extensao_remover "$e"; return; fi
  a="$(meta apt)"; f="$(meta flatpak)"; s="$(meta snap)"; g="$(meta github)"
  # shellcheck disable=SC2086
  { if [ -n "$a" ]; then apt_remover $a; feito=1; fi
    if [ -n "$f" ]; then flatpak_remover $f; feito=1; fi
    if [ -n "$s" ]; then snap_remover $s; feito=1; fi
    if [ -n "$g" ]; then apt_remover "${g#* }"; feito=1; fi; }
  [ $feito = 1 ] || falhar "Este script não define como remover."
}
