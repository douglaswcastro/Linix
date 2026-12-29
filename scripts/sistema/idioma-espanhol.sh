#!/usr/bin/env bash
# nome: Español
# descricao: Coloca o sistema e a sua conta em espanhol (Espanha)
# icone: preferences-desktop-locale-symbolic
# acao: sim
# reiniciar: sessao
# confirmar: Baixa as traduções e atualiza os Flatpaks; vale ao sair e entrar na sessão. As pastas pessoais não mudam agora; no próximo login o Ubuntu pode oferecer renomeá-las (recomendamos manter).
# palavras: idioma lingua língua language traduzir tradução espanhol español spanish

. "$LINIX_RAIZ/lib/idioma.sh"
instalar() { idioma_mudar es_ES; }
