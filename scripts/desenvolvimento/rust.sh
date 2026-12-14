#!/usr/bin/env bash
# nome: Rust
# descricao: Compilador, Cargo e rustup
# verificar: test -x "$HOME/.cargo/bin/rustup" || apt_instalado rustup
# palavras: cargo

instalar() {
  apt_instalar build-essential
  if apt_existe rustup; then
    apt_instalar rustup
    rustup default stable
  else
    baixar https://sh.rustup.rs "$LINIX_TMP/rustup.sh"
    sh "$LINIX_TMP/rustup.sh" -y
  fi
}
remover() {
  if apt_instalado rustup; then apt_remover rustup; else "$HOME/.cargo/bin/rustup" self uninstall $([ "${LINIX_SIM:-0}" != 1 ] || echo -y); fi
}
