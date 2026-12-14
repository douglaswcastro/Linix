#!/usr/bin/env bash
# nome: Codecs e extras
# descricao: MP3, H.264, fontes da Microsoft e RAR
# icone: applications-multimedia-symbolic
# verificar: apt_instalado ubuntu-restricted-extras
# confirmar: A instalação das fontes da Microsoft pede que você aceite a licença no terminal (use Tab e Enter).

instalar() { apt_instalar ubuntu-restricted-extras rar unrar; }
remover() { apt_remover ubuntu-restricted-extras; }
