#!/usr/bin/env bash
# nome: AnyDesk
# descricao: Acesso remoto para ajudar ou receber ajuda
# verificar: apt_instalado anydesk
# confirmar: É um programa de acesso remoto: quem recebe o seu código e é aceito controla o computador. Nunca passe o código a desconhecidos, nem a quem ligar dizendo ser do banco ou do suporte. O pacote liga um serviço junto com o computador; o Linix não define senha de acesso sem supervisão.
# palavras: suporte remoto

instalar() {
  # Quem já seguiu o tutorial oficial tem o repositório com outra chave; um segundo cadastro faria o apt parar.
  apt_atualizar
  if ! apt_existe anydesk; then
    repo_apt anydesk https://keys.anydesk.com/repos/DEB-GPG-KEY "deb [signed-by=@CHAVE@] https://deb.anydesk.com all main"
  fi
  apt_instalar anydesk
}
remover() {
  apt_remover anydesk
  repo_apt_remover anydesk
}
