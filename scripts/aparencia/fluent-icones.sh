#!/usr/bin/env bash
# nome: Ícones Fluent
# descricao: Ícones no estilo do Windows 11
# icone: view-app-grid-symbolic
# palavras: icones
# verificar: test -d "$HOME/.local/share/icons/Fluent-dark"

instalar() {
  tema_do_github vinceliuice/Fluent-icon-theme install.sh -d "$HOME/.local/share/icons"
  usar_tema icon-theme Fluent-light Fluent-dark
}
remover() { largar_tema icon-theme Fluent; rm -rf "$HOME"/.local/share/icons/Fluent "$HOME"/.local/share/icons/Fluent-*; }
