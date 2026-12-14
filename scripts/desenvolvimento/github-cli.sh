#!/usr/bin/env bash
# nome: GitHub CLI
# descricao: Comando gh, do repositório oficial
# verificar: command -v gh

instalar() {
  repo_apt github-cli https://cli.github.com/packages/githubcli-archive-keyring.gpg \
    "deb [arch=$(dpkg --print-architecture) signed-by=@CHAVE@] https://cli.github.com/packages stable main"
  apt_instalar gh
}
remover() { apt_remover gh; repo_apt_remover github-cli; }
