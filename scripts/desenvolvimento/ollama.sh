#!/usr/bin/env bash
# nome: Ollama
# descricao: Roda modelos de inteligência artificial no próprio computador
# verificar: test -x /usr/local/bin/ollama || command -v ollama
# confirmar: O download tem vários GB, e cada modelo baixado depois ocupa mais alguns. O Ollama fica rodando como serviço do sistema.
# palavras: ia ai llm llama

instalar() {
  command -v lspci >/dev/null || apt_instalar pciutils
  # Sem o nvidia-smi funcionando, o instalador oficial traria o CUDA de outro repositório, que briga com o driver do Ubuntu.
  if lspci -d '10de:' | grep NVIDIA >/dev/null && ! nvidia-smi >/dev/null 2>&1; then
    falhar "Há uma placa NVIDIA sem o driver funcionando. Instale antes o item NVIDIA, em Drivers, reinicie e volte aqui."
  fi
  apt_instalar curl zstd
  baixar https://ollama.com/install.sh "$LINIX_TMP/ollama.sh"
  sh "$LINIX_TMP/ollama.sh"
}
remover() {
  local modelos=/usr/share/ollama/.ollama/models
  if systemctl cat ollama.service >/dev/null 2>&1; then
    sudo systemctl disable --now ollama.service
    sudo rm -f /etc/systemd/system/ollama.service
    sudo systemctl daemon-reload
  fi
  sudo rm -f /usr/local/bin/ollama
  sudo rm -rf /usr/local/lib/ollama
  if command -v ollama >/dev/null; then
    aviso "Ainda há um comando ollama que não veio do instalador oficial. Remova-o pela ferramenta que o instalou."
  fi
  sudo test -d "$modelos" || return 0
  # Os modelos só saem com uma resposta de verdade: perguntar() diria "sim" sozinho com LINIX_SIM=1.
  if [ "${LINIX_SIM:-0}" != 1 ] && [ -t 0 ] && perguntar "Apagar também os modelos baixados, em %s?" "$modelos"; then
    sudo rm -rf "${modelos:?}"
    return 0
  fi
  info "Modelos preservados em %s. Instalar de novo os aproveita." "$modelos"
  info "Para apagar à mão: sudo rm -rf %s" "$modelos"
}
