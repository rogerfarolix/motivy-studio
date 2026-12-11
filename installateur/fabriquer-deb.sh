#!/usr/bin/env bash
# Assemble une archive Debian amd64 ou arm64 à partir du dépôt.
set -euo pipefail
umask 022
racine="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
arch="${1:-$(dpkg --print-architecture)}"
destination="${2:-$racine/dist}"
case "$arch" in
    amd64) electron_arch=x64; machine='X86-64'; plateforme=x86_64 ;;
    arm64) electron_arch=arm64; machine='AArch64'; plateforme=aarch64 ;;
    *) printf 'Architecture non prise en charge : %s\n' "$arch" >&2; exit 2 ;;
esac
if [[ ! -f "$racine/desktop/node_modules/electron/checksums.json" ]]; then
    npm --prefix "$racine/desktop" ci --include=dev --ignore-scripts --no-fund --no-audit
fi
version="$(tr -d '\n\r' < "$racine/VERSION")-1"
electron_version="$(node -p 'require(process.argv[1]).packages["node_modules/electron"].version' "$racine/desktop/package-lock.json")"
nom_zip="electron-v$electron_version-linux-$electron_arch.zip"
somme="$(node -p 'require(process.argv[1])[process.argv[2]]' "$racine/desktop/node_modules/electron/checksums.json" "$nom_zip")"

travail="$(mktemp -d)"
trap 'rm -r -- "$travail"' EXIT
archive="${MOTIVY_ELECTRON_ZIP:-$travail/$nom_zip}"
if [[ ! -f "$archive" ]]; then
    curl --fail --location --retry 3 --connect-timeout 20 --speed-time 45 --speed-limit 1024 \
        --output "$archive" "https://github.com/electron/electron/releases/download/v$electron_version/$nom_zip"
fi
printf '%s  %s\n' "$somme" "$archive" | sha256sum --check -

paquet="$travail/paquet"
application="$paquet/usr/lib/motivy-studio"
mkdir -p "$application/electron" "$paquet/DEBIAN" "$paquet/usr/share/doc/motivy-studio"
unzip -q "$archive" -d "$application/electron"
readelf -h "$application/electron/electron" | grep -q "$machine"
# Le binaire de sandbox Electron doit appartenir à root dans le paquet.
chmod 4755 "$application/electron/chrome-sandbox"

cd "$racine"
# Git limite le contenu aux sources publiables et exclut les médias locaux et les environnements.
{
    git ls-files -z -- VERSION desktop profils publisher python scripts skills
    printf '%s\0' desktop/renderer/preparation.html python/preparer_linux.py
} | sort -zu | while IFS= read -r -d '' fichier; do
    case "$fichier" in
        python/tests/*|desktop/package-lock.json|desktop/launch.cjs) continue ;;
    esac
    install -D -m 644 "$fichier" "$application/$fichier"
done
python_dependance='python3 (>= 3.12)'
if [[ -n "${MOTIVY_WHEELHOUSE:-}" ]]; then
    python_dependance+=', python3 (<< 3.13)'
    mkdir -p "$application/python/wheels"
    for roue in "$MOTIVY_WHEELHOUSE"/*.whl; do
        case "${roue##*/}" in
            *-any.whl|*-"$plateforme".whl|*_"$plateforme".whl)
                install -m 644 "$roue" "$application/python/wheels/" ;;
            *) printf 'Roue incompatible avec %s : %s\n' "$arch" "$roue" >&2; exit 2 ;;
        esac
    done
    (
        cd "$application/python/wheels"
        sha256sum -- *.whl > SHA256SUMS
    )
fi
if [[ -n "${MOTIVY_CHROMIUM_CACHE:-}" ]]; then
    if [[ -z "${MOTIVY_WHEELHOUSE:-}" ]]; then
        printf '%s\n' 'Chromium embarqué nécessite les roues Python du même moteur Playwright.' >&2
        exit 2
    fi
    mkdir -p "$application/chromium"
    cp -a -- "$MOTIVY_CHROMIUM_CACHE"/chromium_headless_shell-* "$MOTIVY_CHROMIUM_CACHE"/ffmpeg-* "$application/chromium/"
    navigateur="$(find "$application/chromium" -name chrome-headless-shell -type f -print -quit)"
    readelf -h "$navigateur" | grep -q "$machine"
fi
install -D -m 755 installateur/deb/motivy-studio "$paquet/usr/bin/motivy-studio"
install -D -m 644 installateur/deb/motivy-studio.desktop "$paquet/usr/share/applications/org.motivy.Studio.desktop"
icone="$paquet/usr/share/icons/hicolor/256x256/apps/motivy-studio.png"
mkdir -p "$(dirname "$icone")"
ffmpeg -nostdin -loglevel error -i desktop/icon.ico -vf scale=256:256 -frames:v 1 -update 1 "$icone"
install -m 644 LICENSE NOTICE "$paquet/usr/share/doc/motivy-studio/"

cat > "$paquet/DEBIAN/control" <<CONTROL
Package: motivy-studio
Version: $version
Architecture: $arch
Maintainer: Roger Gnanih <rogergnanih66@gmail.com>
Section: video
Priority: optional
Installed-Size: $(du -sk "$paquet/usr" | cut -f1)
Depends: $python_dependance, python3-venv, ffmpeg, ca-certificates, libasound2t64 | libasound2, libcups2t64 | libcups2, libglib2.0-0t64 | libglib2.0-0, libgtk-3-0t64 | libgtk-3-0, libatk1.0-0t64 | libatk1.0-0, libatk-bridge2.0-0t64 | libatk-bridge2.0-0, libatspi2.0-0t64 | libatspi2.0-0, libnss3, libnspr4, libgbm1, libdrm2, libdbus-1-3, libxkbcommon0, libxcomposite1, libxdamage1, libxfixes3, libxrandr2, libxext6, libx11-6, libxcb1, libudev1, libpango-1.0-0, libcairo2, libfontconfig1, libgomp1, fonts-liberation
Homepage: https://github.com/rogerfarolix/motivy-studio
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
