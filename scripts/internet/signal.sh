#!/usr/bin/env bash
# nome: Signal
# descricao: Mensagens com criptografia de ponta a ponta
# requer: test "$(dpkg --print-architecture)" = amd64
# requer_aviso: Só existe para processadores Intel e AMD de 64 bits
# verificar: apt_instalado signal-desktop

instalar() {
  # Quem já seguiu o tutorial oficial tem o repositório com outra chave; um segundo cadastro faria o apt parar.
  apt_atualizar
  if ! apt_existe signal-desktop; then
    repo_apt signal https://updates.signal.org/desktop/apt/keys.asc \
      "deb [arch=amd64 signed-by=@CHAVE@] https://updates.signal.org/desktop/apt xenial main"
  fi
  apt_instalar signal-desktop
}
remover() {
  apt_remover signal-desktop
  repo_apt_remover signal
}
