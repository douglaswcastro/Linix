#!/usr/bin/env bash
# Gera dist/linix_<versão>_all.deb. Uso: ./empacotar.sh [versão]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
VERSAO="${1:-$(cat VERSAO)}"
ID=io.github.douglaswcastro.linix
D="$(mktemp -d)"; trap 'rm -rf "$D"' EXIT
chmod 755 "$D"
mkdir -p "$D"/{DEBIAN,usr/bin,usr/share/linix,usr/share/applications,usr/share/icons/hicolor/scalable/apps} dist
cp -r app dados lib perfis scripts linix.sh instalar.sh otimizar-ubuntu-geral.sh "$D/usr/share/linix/"
echo "$VERSAO" > "$D/usr/share/linix/VERSAO"
find "$D" -name __pycache__ -prune -exec rm -rf {} +
cp "dados/$ID.desktop" "$D/usr/share/applications/"
cp "dados/$ID.svg" "$D/usr/share/icons/hicolor/scalable/apps/"
install -D -m 644 LICENSE "$D/usr/share/doc/linix/copyright"
ln -s ../share/linix/linix.sh "$D/usr/bin/linix"
chmod -R u=rwX,go=rX "$D/usr"
cat > "$D/DEBIAN/control" <<FIM
Package: linix
Version: $VERSAO
Section: admin
Priority: optional
Architecture: all
Depends: bash, sudo, curl, python3 (>= 3.10), python3-gi, gir1.2-gtk-3.0, gir1.2-vte-2.91
Recommends: zenity, flatpak
Maintainer: Douglas Castro <douglaswcastro@users.noreply.github.com>
Homepage: https://github.com/douglaswcastro/linix
Description: Pós-instalação para Ubuntu e derivados
 Catálogo gráfico de programas, drivers, jogos, temas e ajustes do sistema.
FIM
dpkg-deb --root-owner-group --build "$D" "dist/linix_${VERSAO}_all.deb"
