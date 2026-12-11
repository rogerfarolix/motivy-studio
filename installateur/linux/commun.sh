#!/usr/bin/env bash
# Fonctions partagées par les scripts de paquets Linux (deb, rpm, AppImage, archive).
# À charger avec `source`. Définit assembler_application <arch> <dossier> <travail>.

racine="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
version_app="$(tr -d '\n\r' < "$racine/VERSION")"

# Renseigne electron_arch, machine (ELF) et plateforme (roues Python) selon l'architecture Debian.
architecture_debian() {
    case "$1" in
        amd64) electron_arch=x64; machine='X86-64'; plateforme=x86_64 ;;
        arm64) electron_arch=arm64; machine='AArch64'; plateforme=aarch64 ;;
        *) printf 'Architecture non prise en charge : %s\n' "$1" >&2; return 2 ;;
    esac
}

# Copie Electron, les sources, les roues Python et Chromium dans <dossier> (usr/lib/motivy-studio).
# Renseigne python_dependance pour les métadonnées du paquet.
assembler_application() {
    local arch="$1" application="$2" travail="$3"
    architecture_debian "$arch" || return
    if [[ ! -f "$racine/desktop/node_modules/electron/checksums.json" ]]; then
        npm --prefix "$racine/desktop" ci --include=dev --ignore-scripts --no-fund --no-audit
    fi
    local electron_version nom_zip somme archive
    electron_version="$(node -p 'require(process.argv[1]).packages["node_modules/electron"].version' "$racine/desktop/package-lock.json")"
    nom_zip="electron-v$electron_version-linux-$electron_arch.zip"
    somme="$(node -p 'require(process.argv[1])[process.argv[2]]' "$racine/desktop/node_modules/electron/checksums.json" "$nom_zip")"
    archive="${MOTIVY_ELECTRON_ZIP:-$travail/$nom_zip}"
    if [[ ! -f "$archive" ]]; then
        curl --fail --silent --show-error --location --retry 3 --connect-timeout 20 --speed-time 45 --speed-limit 1024 \
            --output "$archive" "https://github.com/electron/electron/releases/download/v$electron_version/$nom_zip"
    fi
    printf '%s  %s\n' "$somme" "$archive" | sha256sum --check -

    mkdir -p "$application/electron"
    unzip -q "$archive" -d "$application/electron"
    readelf -h "$application/electron/electron" | grep -q "$machine"

    (
        cd "$racine"
        # Git limite le contenu aux sources publiables et exclut les médias locaux et les environnements.
        {
            git ls-files -z -- VERSION desktop profils modeles publisher python scripts skills
            printf '%s\0' desktop/renderer/preparation.html python/preparer_linux.py
        } | sort -zu | while IFS= read -r -d '' fichier; do
            case "$fichier" in
                python/tests/*|desktop/package-lock.json|desktop/launch.cjs) continue ;;
            esac
            install -D -m 644 "$fichier" "$application/$fichier"
        done
    )

    python_dependance='python3 (>= 3.12)'
    if [[ -n "${MOTIVY_WHEELHOUSE:-}" ]]; then
        python_dependance+=', python3 (<< 3.13)'
        mkdir -p "$application/python/wheels"
        local roue
        for roue in "$MOTIVY_WHEELHOUSE"/*.whl; do
            case "${roue##*/}" in
                *-any.whl|*-"$plateforme".whl|*_"$plateforme".whl)
                    install -m 644 "$roue" "$application/python/wheels/" ;;
                *) printf 'Roue incompatible avec %s : %s\n' "$arch" "$roue" >&2; return 2 ;;
            esac
        done
        (cd "$application/python/wheels" && sha256sum -- *.whl > SHA256SUMS)
    fi
    if [[ -n "${MOTIVY_CHROMIUM_CACHE:-}" ]]; then
        if [[ -z "${MOTIVY_WHEELHOUSE:-}" ]]; then
            printf '%s\n' 'Chromium embarqué nécessite les roues Python du même moteur Playwright.' >&2
            return 2
        fi
        mkdir -p "$application/chromium"
        cp -a -- "$MOTIVY_CHROMIUM_CACHE"/chromium_headless_shell-* "$MOTIVY_CHROMIUM_CACHE"/ffmpeg-* "$application/chromium/"
        local navigateur
        navigateur="$(find "$application/chromium" -name chrome-headless-shell -type f -print -quit)"
        readelf -h "$navigateur" | grep -q "$machine"
    fi
}

# Installe icônes, entrée de menu et métadonnées AppStream sous <préfixe> (ex. paquet/usr).
installer_integration() {
    local prefixe="$1" taille
    for taille in 16 32 48 64 128 256; do
        install -D -m 644 "$racine/installateur/linux/icones/${taille}x${taille}/motivy-studio.png" \
            "$prefixe/share/icons/hicolor/${taille}x${taille}/apps/motivy-studio.png"
    done
    install -D -m 644 "$racine/installateur/linux/motivy-studio.desktop" \
        "$prefixe/share/applications/motivy-studio.desktop"
    mkdir -p "$prefixe/share/metainfo"
    sed -e "s/@VERSION@/$version_app/" -e "s/@DATE@/$(date -u -d "@${SOURCE_DATE_EPOCH:-$(date +%s)}" +%F)/" \
        "$racine/installateur/linux/org.motivy.Studio.metainfo.xml" > "$prefixe/share/metainfo/org.motivy.Studio.metainfo.xml"
    chmod 644 "$prefixe/share/metainfo/org.motivy.Studio.metainfo.xml"
}
