#!/usr/bin/env bash
# nome: Ícones Numix Circle
# descricao: Todos os ícones em forma de círculo
# icone: view-app-grid-symbolic
# palavras: icones redondos
# apt: numix-icon-theme-circle

instalar() { apt_instalar numix-icon-theme-circle; gset org.gnome.desktop.interface icon-theme Numix-Circle; }
remover() { largar_tema icon-theme Numix-Circle; apt_remover numix-icon-theme-circle; }
