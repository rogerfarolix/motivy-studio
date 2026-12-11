#!/usr/bin/env bash
# Assemble une AppImage amd64 ou arm64 à partir du dépôt.
# Usage : fabriquer-appimage.sh [amd64|arm64] [dossier de sortie]
set -euo pipefail
umask 022
source "$(dirname "${BASH_SOURCE[0]}")/linux/commun.sh"
arch="${1:-$(dpkg --print-architecture)}"
destination="${2:-$racine/dist}"
architecture_debian "$arch"
case "$arch" in
    amd64) outil_nom=x86_64 ;;
    arm64) outil_nom=aarch64 ;;
esac

travail="$(mktemp -d)"
trap 'rm -r -- "$travail"' EXIT

# appimagetool : MOTIVY_APPIMAGETOOL pointe vers une copie locale, sinon téléchargement de la version 1.9.1 vérifiée.
outil="${MOTIVY_APPIMAGETOOL:-}"
if [[ -z "$outil" ]]; then
    case "$outil_nom" in
        x86_64) somme_outil=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0 ;;
        aarch64) somme_outil=f0837e7448a0c1e4e650a93bb3e85802546e60654ef287576f46c71c126a9158 ;;
    esac
    outil="$travail/appimagetool"
    curl --fail --silent --show-error --location --retry 3 --connect-timeout 20 --output "$outil" \
        "https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-$outil_nom.AppImage"
    printf '%s  %s\n' "$somme_outil" "$outil" | sha256sum --check -
    chmod +x "$outil"
fi

appdir="$travail/Motivy_Studio.AppDir"
application="$appdir/usr/lib/motivy-studio"
mkdir -p "$application"
assembler_application "$arch" "$application" "$travail"

install -D -m 755 "$racine/installateur/linux/AppRun" "$appdir/AppRun"
installer_integration "$appdir/usr"
# L'AppImage exige l'entrée de menu et l'icône à la racine.
cp "$appdir/usr/share/applications/org.motivy.Studio.desktop" "$appdir/org.motivy.Studio.desktop"
cp "$appdir/usr/share/icons/hicolor/256x256/apps/motivy-studio.png" "$appdir/motivy-studio.png"
ln -s motivy-studio.png "$appdir/.DirIcon"
# Exec doit viser AppRun : appimaged et AppImageLauncher réécrivent ensuite la ligne.
sed -i 's/^Exec=.*/Exec=AppRun %U/; /^TryExec=/d' "$appdir/org.motivy.Studio.desktop"
desktop-file-validate "$appdir/org.motivy.Studio.desktop"

mkdir -p "$destination"
livrable="$destination/Motivy_Studio-${version_app}-${outil_nom}.AppImage"
# --appimage-extract-and-run : appimagetool lui-même demande FUSE 2, absent d'Ubuntu 24.04 et des CI.
ARCH="$outil_nom" "$outil" --appimage-extract-and-run --no-appstream "$appdir" "$livrable"
chmod 755 "$livrable"
printf '%s\n' "$livrable"
