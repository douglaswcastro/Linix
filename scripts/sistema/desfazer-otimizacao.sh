#!/usr/bin/env bash
# nome: Desfazer otimização
# descricao: Volta serviços, memória e visual ao que eram antes da Otimização completa
# icone: edit-undo-symbolic
# acao: sim
# reiniciar: sim
# confirmar: Religa os serviços desligados e restaura o visual anterior. Se não houver registro do estado anterior, o Linix pergunta se pode usar os padrões do Ubuntu.
# palavras: reverter restaurar

. "$LINIX_RAIZ/lib/otimizacao.sh"
instalar() { otim_desfazer; }
