#!/usr/bin/env bash
# Assemble une archive .tar.gz portable (sans installation) amd64 ou arm64.
# Usage : fabriquer-archive.sh [amd64|arm64] [dossier de sortie]
set -euo pipefail
umask 022
source "$(dirname "${BASH_SOURCE[0]}")/linux/commun.sh"
arch="${1:-$(dpkg --print-architecture)}"
destination="${2:-$racine/dist}"
architecture_debian "$arch"

travail="$(mktemp -d)"
trap 'rm -r -- "$travail"' EXIT
dossier="motivy-studio-$version_app-linux-$plateforme"
cible="$travail/$dossier"
mkdir -p "$cible/usr/lib/motivy-studio"
assembler_application "$arch" "$cible/usr/lib/motivy-studio" "$travail"
install -D -m 755 "$racine/installateur/deb/motivy-studio" "$cible/usr/bin/motivy-studio"
installer_integration "$cible/usr"
install -m 755 "$racine/installateur/linux/installer-utilisateur.sh" "$cible/installer.sh"
install -m 644 "$racine/LICENSE" "$racine/NOTICE" "$cible/"

mkdir -p "$destination"
livrable="$destination/$dossier.tar.gz"
tar --owner=0 --group=0 --numeric-owner --sort=name -C "$travail" -czf "$livrable" "$dossier"
printf '%s\n' "$livrable"
