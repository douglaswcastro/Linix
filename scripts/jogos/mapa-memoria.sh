#!/usr/bin/env bash
# nome: Limite de memória para jogos
# descricao: Aumenta o vm.max_map_count, exigido por alguns jogos no Proton
# icone: applications-games-symbolic
# verificar: test "$(sysctl -n vm.max_map_count)" -ge 1048576
# palavras: max_map_count proton
# remover: nao

instalar() {
  echo 'vm.max_map_count=1048576' | sudo tee /etc/sysctl.d/99-linix-jogos.conf >/dev/null
  sudo sysctl -w vm.max_map_count=1048576
}
