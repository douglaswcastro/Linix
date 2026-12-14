#!/usr/bin/env bash
# nome: Ícones Colloid
# descricao: Ícones coloridos de cantos arredondados
# icone: view-app-grid-symbolic
# palavras: icones
# verificar: test -d "$HOME/.local/share/icons/Colloid-Dark"

instalar() {
  tema_do_github vinceliuice/Colloid-icon-theme install.sh -d "$HOME/.local/share/icons"
  usar_tema icon-theme Colloid-Light Colloid-Dark
}
remover() { largar_tema icon-theme Colloid; rm -rf "$HOME"/.local/share/icons/Colloid "$HOME"/.local/share/icons/Colloid-*; }
