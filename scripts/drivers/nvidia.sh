#!/usr/bin/env bash
# nome: NVIDIA
# descricao: Detecta a placa e instala o driver recomendado pelo Ubuntu
# requer: lspci | grep -Ei 'vga|3d|display' | grep -i nvidia
# requer_aviso: Nenhuma placa NVIDIA encontrada
# acao: sim
# reiniciar: sim

instalar() {
  lspci | grep -Ei 'vga|3d|display' | grep -i nvidia >/dev/null || falhar "Nenhuma placa NVIDIA encontrada."
  apt_instalar ubuntu-drivers-common
  sudo ubuntu-drivers install
}
