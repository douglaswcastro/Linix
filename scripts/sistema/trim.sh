#!/usr/bin/env bash
# nome: TRIM semanal do SSD
# descricao: Mantém a velocidade do SSD ao longo do tempo
# icone: drive-harddisk-solidstate-symbolic
# verificar: systemctl is-enabled --quiet fstrim.timer
# palavras: disco
# remover: nao

instalar() { sudo systemctl enable --now fstrim.timer; }
