#!/usr/bin/env bash
# nome: Reparar pacotes
# descricao: Conclui instalações interrompidas e corrige dependências quebradas
# icone: emblem-system-symbolic
# acao: sim

instalar() {
  sudo dpkg --configure -a
  apt_ install -f -y
  apt_atualizar --forcar
}
