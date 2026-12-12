#!/usr/bin/env bash
# Assemble un paquet RPM (Fedora, openSUSE...) x86_64 ou aarch64 à partir du dépôt.
# Usage : fabriquer-rpm.sh [amd64|arm64] [dossier de sortie]
set -euo pipefail
umask 022
source "$(dirname "${BASH_SOURCE[0]}")/linux/commun.sh"
arch="${1:-amd64}"
destination="${2:-$racine/dist}"
architecture_debian "$arch"
command -v rpmbuild >/dev/null || { printf '%s\n' 'rpmbuild est requis (paquet rpm ou rpm-build).' >&2; exit 1; }

travail="$(mktemp -d)"
trap 'rm -r -- "$travail"' EXIT
arbre="$travail/arbre"
application="$arbre/usr/lib/motivy-studio"
mkdir -p "$application" "$arbre/usr/share/licenses/motivy-studio"
assembler_application "$arch" "$application" "$travail"
chmod 755 "$application/electron/chrome-sandbox"
install -D -m 755 "$racine/installateur/deb/motivy-studio" "$arbre/usr/bin/motivy-studio"
installer_integration "$arbre/usr"
install -m 644 "$racine/LICENSE" "$racine/NOTICE" "$arbre/usr/share/licenses/motivy-studio/"

mkdir -p "$destination" "$travail/rpm"
rpmbuild -bb --target "$plateforme" --quiet \
    --define "_topdir $travail/rpm" \
    --define "_rpmdir $destination" \
    --define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm" \
    --define "_binary_payload w19.zstdio" \
    --define "version_app $version_app" \
    --define "arbre $arbre" \
    "$racine/installateur/linux/rpm/motivy-studio.spec"
printf '%s\n' "$destination/motivy-studio-$version_app-1.$plateforme.rpm"
