#!/usr/bin/env bash
# nome: Visual Studio Code
# descricao: Editor da Microsoft (repositório oficial)
# verificar: apt_instalado code || snap list code

instalar() {
  # Evita o conflito com o arquivo que o próprio pacote "code" cria.
  if ! apt_existe code; then
    repo_apt vscode https://packages.microsoft.com/keys/microsoft.asc \
      "deb [arch=amd64,arm64,armhf signed-by=@CHAVE@] https://packages.microsoft.com/repos/code stable main"
  fi
  apt_instalar code
}
remover() {
  if apt_instalado code; then apt_remover code; repo_apt_remover vscode; else snap_remover code; fi
}
