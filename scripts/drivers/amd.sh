#!/usr/bin/env bash
# nome: AMD Radeon
# descricao: Vulkan, OpenCL e aceleração de vídeo. O driver já vem no kernel
# requer: lspci | grep -Ei 'vga|3d|display' | grep -Ei 'amd|ati '
# requer_aviso: Nenhuma placa AMD encontrada
# acao: sim
# reiniciar: sim
# palavras: amdgpu mesa

instalar() {
  lspci | grep -Ei 'vga|3d|display' | grep -Ei 'amd|ati ' >/dev/null || falhar "Nenhuma placa AMD encontrada."
  ativar_i386
  apt_instalar mesa-vulkan-drivers mesa-vulkan-drivers:i386 libgl1-mesa-dri libgl1-mesa-dri:i386 \
    mesa-opencl-icd mesa-va-drivers vulkan-tools
}
