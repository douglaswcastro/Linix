#!/usr/bin/env bash
# nome: Limpeza
# descricao: Remove pacotes órfãos, cache do APT, runtimes sem uso e logs antigos
# icone: user-trash-symbolic
# acao: sim

instalar() {
  apt_ autoremove -y
  apt_ autoclean -y
  if command -v flatpak >/dev/null; then sudo flatpak uninstall --system --unused -y; fi
  sudo journalctl --vacuum-time=14d
}
