#!/usr/bin/env bash
# nome: Onedriver
# descricao: Monta o OneDrive como uma pasta do sistema
# icone: folder-remote-symbolic
# palavras: onedrive microsoft nuvem
# verificar: command -v onedriver

instalar() {
  if ! apt_existe onedriver; then
    local versao base
    versao="$( . /etc/os-release; echo "$VERSION_ID" )"
    base="https://download.opensuse.org/repositories/home:/jstaf/xUbuntu_$versao"
    url_existe "$base/Release.key" || falhar "O Onedriver ainda não publica pacotes para o Ubuntu %s." "$versao"
    repo_apt onedriver "$base/Release.key" "deb [signed-by=@CHAVE@] $base/ /"
  fi
  apt_instalar onedriver
}
remover() { apt_remover onedriver; repo_apt_remover onedriver; }
