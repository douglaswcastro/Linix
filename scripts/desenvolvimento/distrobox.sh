#!/usr/bin/env bash
# nome: Distrobox
# descricao: Usa outras distribuições dentro do seu terminal
# apt: podman distrobox

# Mantém o Podman, que pode estar em uso por conta própria.
remover() { apt_remover distrobox; }
