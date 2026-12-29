#!/usr/bin/env bash
# nome: Português (Brasil)
# descricao: Coloca o sistema e a sua conta em português do Brasil
# icone: preferences-desktop-locale-symbolic
# acao: sim
# reiniciar: sessao
# confirmar: Baixa as traduções e atualiza os Flatpaks; vale ao sair e entrar na sessão. As pastas pessoais não mudam agora; no próximo login o Ubuntu pode oferecer renomeá-las (recomendamos manter).
# palavras: idioma lingua língua language traduzir tradução português portugues brasil

. "$LINIX_RAIZ/lib/idioma.sh"
instalar() { idioma_mudar pt_BR; }
