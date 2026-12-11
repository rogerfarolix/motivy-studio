#!/usr/bin/env bash
# Installe Motivy Studio pour l'utilisateur courant depuis l'archive portable (sans droits root).
# Usage : ./installer.sh            installe dans ~/.local
#         ./installer.sh --retirer  désinstalle
set -euo pipefail
ici="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
donnees="${XDG_DATA_HOME:-$HOME/.local/share}"
cible="$donnees/motivy-studio"
bin="$HOME/.local/bin"

if [[ "${1:-}" == --retirer ]]; then
    rm -rf -- "$cible" "$bin/motivy-studio" "$donnees/applications/org.motivy.Studio.desktop" \
        "$donnees/metainfo/org.motivy.Studio.metainfo.xml"
    rm -f -- "$donnees"/icons/hicolor/*/apps/motivy-studio.png
    printf '%s\n' 'Motivy Studio est retiré. Tes projets restent dans ~/.motivy.'
    exit 0
fi

rm -rf -- "$cible"
mkdir -p "$cible" "$bin" "$donnees/applications"
cp -a "$ici/usr/lib/motivy-studio/." "$cible/"
# Le bac à sable setuid n'est pas possible sans root : le lanceur utilisateur ajoute --no-sandbox si besoin.
chmod 755 "$cible/electron/chrome-sandbox"
mkdir -p "$cible/bin"
sed "s#^racine=.*#racine=\"$cible\"#" "$ici/usr/bin/motivy-studio" \
    | sed 's#^exec "\$racine/electron/electron"#exec "$racine/electron/electron" --no-sandbox#' > "$cible/bin/motivy-studio"
chmod 755 "$cible/bin/motivy-studio"
# Dépendances installées maintenant, pas au premier lancement.
python3 "$cible/python/preparer_linux.py" --systeme || {
    printf '%s\n' 'La préparation du moteur a échoué (réseau ? python3-venv ?). Corrige puis relance ./installer.sh.' >&2
    exit 1
}
ln -sf "$cible/bin/motivy-studio" "$bin/motivy-studio"
cp -a "$ici/usr/share/icons" "$ici/usr/share/metainfo" "$donnees/" 2>/dev/null || true
sed "s#^Exec=.*#Exec=$bin/motivy-studio %U#; /^TryExec=/d" "$ici/usr/share/applications/org.motivy.Studio.desktop" \
    > "$donnees/applications/org.motivy.Studio.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database "$donnees/applications" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$donnees/icons/hicolor" || true
printf '%s\n' 'Motivy Studio est installé. Ouvre-le depuis le menu Applications (ou lance motivy-studio).'
case ":$PATH:" in *":$bin:"*) ;; *) printf 'Ajoute %s à ton PATH pour lancer motivy-studio au terminal.\n' "$bin" ;; esac
