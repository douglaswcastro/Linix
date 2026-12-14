#!/usr/bin/env bash
# nome: Arc
# descricao: Tema clássico, plano, com barra azulada
# icone: applications-graphics-symbolic
# palavras: tema janelas
# apt: arc-theme

instalar() { apt_instalar arc-theme; usar_tema gtk-theme Arc Arc-Dark; }
remover() { largar_tema gtk-theme Arc; apt_remover arc-theme; }
