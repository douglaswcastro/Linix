#!/usr/bin/env bash
# nome: Firefox
# descricao: Navegador da Mozilla
# flatpak: org.mozilla.firefox
# verificar: snap list firefox || apt_instalado firefox || flatpak info org.mozilla.firefox

# O Ubuntu traz o Firefox como snap, e o pacote "firefox" do apt só aponta para ele: o snap sai primeiro.
remover() {
  if snap list firefox >/dev/null 2>&1; then
    aviso "Remover o Firefox do Ubuntu apaga favoritos, senhas e histórico deste computador."
    info "O sistema guarda uma cópia por cerca de 31 dias. Para ver: snap saved. Para voltar, reinstale o snap e use: sudo snap restore NÚMERO"
    perguntar "Remover o Firefox e esses dados?" || falhar "Nada foi removido."
    snap_remover firefox
  fi
  if apt_instalado firefox; then apt_remover firefox; fi
  if flatpak info org.mozilla.firefox >/dev/null 2>&1; then flatpak_remover org.mozilla.firefox; fi
}
