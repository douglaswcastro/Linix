#!/usr/bin/env bash
# nome: Ícones Qogir
# descricao: Ícones planos e discretos
# icone: view-app-grid-symbolic
# palavras: icones
# verificar: test -d "$HOME/.local/share/icons/Qogir-Dark"

instalar() {
  tema_do_github vinceliuice/Qogir-icon-theme install.sh -d "$HOME/.local/share/icons" -t default
  usar_tema icon-theme Qogir-Light Qogir-Dark
}
remover() { largar_tema icon-theme Qogir; rm -rf "$HOME"/.local/share/icons/Qogir "$HOME"/.local/share/icons/Qogir-*; }
