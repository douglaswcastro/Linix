#!/usr/bin/env bash
# nome: Ícones Papirus
# descricao: O conjunto de ícones mais completo
# icone: view-grid-symbolic
# verificar: apt_instalado papirus-icon-theme

instalar() { apt_instalar papirus-icon-theme; gset org.gnome.desktop.interface icon-theme Papirus-Dark; }
remover() { gsettings reset org.gnome.desktop.interface icon-theme; apt_remover papirus-icon-theme; }
