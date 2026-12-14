#!/usr/bin/env bash
# nome: Inicialização mais rápida
# descricao: Não espera a rede ficar pronta para terminar o boot
# icone: system-shutdown-symbolic
# verificar: test "$(systemctl is-enabled NetworkManager-wait-online.service)" = disabled
# requer: systemctl cat NetworkManager-wait-online.service
# requer_aviso: Este computador não usa o serviço que atrasa o boot

instalar() { sudo systemctl disable NetworkManager-wait-online.service; }
remover() { sudo systemctl enable NetworkManager-wait-online.service; }
