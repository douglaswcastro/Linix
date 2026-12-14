#!/usr/bin/env bash
# nome: Docker
# descricao: Docker Engine, Buildx e Compose do repositório oficial
# verificar: command -v docker
# reiniciar: sim
# confirmar: Seu usuário entrará no grupo docker, o que na prática equivale a acesso root sem senha.

instalar() {
  local c; c="$(codinome)"
  if command -v docker >/dev/null; then
    info "Docker já instalado; ajustando só o grupo."
  elif url_existe "https://download.docker.com/linux/ubuntu/dists/$c/Release"; then
    repo_apt docker https://download.docker.com/linux/ubuntu/gpg \
      "deb [arch=$(dpkg --print-architecture) signed-by=@CHAVE@] https://download.docker.com/linux/ubuntu $c stable"
    apt_instalar docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  else
    apt_instalar docker.io docker-compose-v2
  fi
  sudo usermod -aG docker "$USER"
  info "Saia da sessão e entre de novo para usar o docker sem sudo."
}
remover() {
  if apt_instalado docker-ce; then
    apt_remover docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    repo_apt_remover docker
  else
    apt_remover docker.io
  fi
  info "Imagens e volumes continuam em /var/lib/docker."
}
