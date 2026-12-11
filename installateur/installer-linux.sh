#!/usr/bin/env bash
# Installation de Motivy Studio sous Linux en une commande :
#   curl -fsSL https://raw.githubusercontent.com/thekiller-dev/motivy-studio/main/installateur/installer-linux.sh | bash
# Télécharge le paquet de la dernière version (deb ou rpm), le vérifie, l'installe avec toutes ses dépendances
# (Python, Chromium, FFmpeg...) puis pose l'icône dans le menu Applications. Le premier lancement ne télécharge plus rien.
set -euo pipefail

depot="${MOTIVY_REPO:-thekiller-dev/motivy-studio}"
version="${MOTIVY_VERSION:-}"

echo_etape() { printf '\n== %s\n' "$*"; }
echec() { printf 'Erreur : %s\n' "$*" >&2; exit 1; }

[[ "$(uname -s)" == Linux ]] || echec "ce script est réservé à Linux."
case "$(uname -m)" in
    x86_64) arch_deb=amd64; arch_rpm=x86_64 ;;
    aarch64|arm64) arch_deb=arm64; arch_rpm=aarch64 ;;
    *) echec "architecture non prise en charge : $(uname -m)." ;;
esac
for outil in curl sha256sum; do command -v "$outil" >/dev/null || echec "$outil est requis."; done

if command -v apt-get >/dev/null; then format=deb
elif command -v dnf >/dev/null; then format=rpm
else echec "distribution non reconnue (apt ou dnf requis). Utilise l'AppImage ou l'archive : voir le README."
fi

sudo=""
if (( EUID != 0 )); then
    command -v sudo >/dev/null || echec "sudo est requis pour installer le paquet."
    sudo=sudo
fi

echo_etape "Recherche de la dernière version"
if [[ -z "$version" ]]; then
    version="$(curl -fsSL "https://api.github.com/repos/$depot/releases/latest" | sed -n 's/.*"tag_name": *"v\{0,1\}\([^"]*\)".*/\1/p' | head -n1)"
fi
[[ -n "$version" ]] || echec "aucune version publiée trouvée pour $depot."
printf 'Version %s\n' "$version"

if [[ $format == deb ]]; then fichier="motivy-studio_${version}-1_${arch_deb}.deb"
else fichier="motivy-studio-${version}-1.${arch_rpm}.rpm"
fi
base="https://github.com/$depot/releases/download/v$version"
travail="$(mktemp -d)"
trap 'rm -r -- "$travail"' EXIT

echo_etape "Téléchargement de $fichier"
curl -fL --retry 3 --progress-bar -o "$travail/$fichier" "$base/$fichier"
curl -fsSL --retry 3 -o "$travail/SHA256SUMS" "$base/SHA256SUMS"
(cd "$travail" && grep -F -- " $fichier" SHA256SUMS | sha256sum --check -) || echec "somme de contrôle incorrecte."

echo_etape "Installation (Python, Chromium et FFmpeg compris, quelques minutes)"
if [[ $format == deb ]]; then
    $sudo apt-get update -qq || true
    $sudo apt-get install -y "$travail/$fichier"
else
    $sudo dnf install -y "$travail/$fichier"
fi

printf '\nMotivy Studio est installé. Ouvre-le depuis le menu Applications (icône Motivy Studio), ou lance : motivy-studio\n'
