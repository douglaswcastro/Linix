#!/usr/bin/env bash
# nome: Otimização completa
# descricao: zram, kernel, serviços e visual escuro. Pergunta no terminal o que manter
# icone: power-profile-performance-symbolic
# acao: sim
# reiniciar: sim
# confirmar: Desliga serviços em segundo plano (impressora, bluetooth, indexador...) e troca o visual do GNOME. Responda às perguntas no terminal para manter o que você usa. Dá para voltar atrás em Sistema > Desfazer otimização.

. "$LINIX_RAIZ/lib/otimizacao.sh"
instalar() {
  otim_salvar
  # O sudo limpa o ambiente: o idioma vai por extenso.
  sudo env LINIX_IDIOMA="${LINIX_IDIOMA:-pt}" bash "$OTIM_SCRIPT"
}
