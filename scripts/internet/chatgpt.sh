#!/usr/bin/env bash
# nome: ChatGPT
# descricao: Aplicativo oficial da OpenAI (em prévia no Linux)
# requer: case "$(dpkg --print-architecture)" in amd64|arm64) ;; *) false ;; esac && dpkg --compare-versions "$(getconf GNU_LIBC_VERSION | cut -d' ' -f2)" ge 2.39
# requer_aviso: Precisa do Ubuntu 24.04 ou mais novo, em 64 bits
# verificar: apt_instalado chatgpt
# palavras: ia ai codex openai

# O pacote cadastra o próprio repositório. Um segundo cadastro, com outra chave, faria o apt parar.
instalar() {
  local arq
  arq="$(dpkg --print-architecture)"
  baixar "https://persistent.oaistatic.com/codex-app-prod/linux/deb/latest/chatgpt_$arq.deb" "$LINIX_TMP/chatgpt.deb"
  chmod 755 "$LINIX_TMP"
  apt_instalar "$LINIX_TMP/chatgpt.deb"
}
# O repositório fica: o pacote anota que já o cadastrou e, sem ele, reinstalar deixaria o app sem atualizações.
remover() { apt_remover chatgpt; }
