#!/usr/bin/env bash
# Assemble une archive Debian amd64 ou arm64 à partir du dépôt.
set -euo pipefail
umask 022
source "$(dirname "${BASH_SOURCE[0]}")/linux/commun.sh"
arch="${1:-$(dpkg --print-architecture)}"
destination="${2:-$racine/dist}"
version="$version_app-1"

travail="$(mktemp -d)"
trap 'rm -r -- "$travail"' EXIT

paquet="$travail/paquet"
application="$paquet/usr/lib/motivy-studio"
mkdir -p "$application" "$paquet/DEBIAN" "$paquet/usr/share/doc/motivy-studio"
assembler_application "$arch" "$application" "$travail"
# Le binaire de sandbox Electron doit appartenir à root dans le paquet.
chmod 4755 "$application/electron/chrome-sandbox"

install -D -m 755 "$racine/installateur/deb/motivy-studio" "$paquet/usr/bin/motivy-studio"
installer_integration "$paquet/usr"
install -m 755 "$racine/installateur/deb/postinst" "$racine/installateur/deb/postrm" "$paquet/DEBIAN/"
install -m 644 "$racine/LICENSE" "$racine/NOTICE" "$paquet/usr/share/doc/motivy-studio/"

cat > "$paquet/DEBIAN/control" <<CONTROL
Package: motivy-studio
Version: $version
Architecture: $arch
Maintainer: Roger Gnanih <rogergnanih66@gmail.com>
Section: video
Priority: optional
Installed-Size: $(du -sk "$paquet/usr" | cut -f1)
Depends: $python_dependance, python3-venv, ffmpeg, ca-certificates, libasound2t64 | libasound2, libcups2t64 | libcups2, libglib2.0-0t64 | libglib2.0-0, libgtk-3-0t64 | libgtk-3-0, libatk1.0-0t64 | libatk1.0-0, libatk-bridge2.0-0t64 | libatk-bridge2.0-0, libatspi2.0-0t64 | libatspi2.0-0, libnss3, libnspr4, libgbm1, libdrm2, libdbus-1-3, libxkbcommon0, libxcomposite1, libxdamage1, libxfixes3, libxrandr2, libxext6, libx11-6, libxcb1, libudev1, libpango-1.0-0, libcairo2, libfontconfig1, libgomp1, fonts-liberation
Homepage: https://github.com/thekiller-dev/motivy-studio
Description: montage vidéo et création de visuels sur le poste de travail
 Application graphique de montage vertical, de génération de visuels
 et de carrousels, avec transcription locale et serveur MCP.
CONTROL

mkdir -p "$destination"
livrable="$destination/motivy-studio_${version}_${arch}.deb"
construction="$(mktemp --tmpdir="$destination" .motivy-deb.XXXXXX)"
trap 'rm -r -- "$travail" "$construction"' EXIT
dpkg-deb -Zzstd -z3 --root-owner-group --build "$paquet" "$construction"
chmod 644 "$construction"
mv -- "$construction" "$livrable"
trap 'rm -r -- "$travail"' EXIT
printf '%s\n' "$livrable"
