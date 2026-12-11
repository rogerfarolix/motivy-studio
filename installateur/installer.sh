#!/usr/bin/env bash
# Prépare Motivy dans le dépôt, avec les outils système déjà installés.
set -euo pipefail

racine="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
venv="$racine/python/venv"

case "${1:-}" in
    "") raccourci=1 ;;
    --sans-raccourci) raccourci=0 ;;
    *) printf 'Usage : %s [--sans-raccourci]\n' "$0" >&2; exit 2 ;;
esac
if (( $# > 1 )); then
    printf 'Usage : %s [--sans-raccourci]\n' "$0" >&2
    exit 2
fi

for outil in python3 ffmpeg ffprobe node npm; do
    if ! command -v "$outil" >/dev/null; then
        printf 'Outil manquant : %s. Consulte les prérequis Linux du README.\n' "$outil" >&2
        exit 1
    fi
done

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    printf 'Python 3.11 ou plus récent est requis.\n' >&2
    exit 1
fi
if ! node -e 'process.exit(Number(process.versions.node.split(".")[0]) < 22 ? 1 : 0)'; then
    printf 'Node.js 22 ou plus récent est requis.\n' >&2
    exit 1
fi

printf '\n== Environnement Python\n'
if [[ ! -x "$venv/bin/python" ]]; then
    python3 -m venv "$venv"
fi
"$venv/bin/python" -m pip install --timeout 120 -r "$racine/python/requirements.txt"
"$venv/bin/python" -m playwright install chromium --only-shell

printf '\n== Application de bureau\n'
npm --prefix "$racine/desktop" ci --include=dev --ignore-scripts --no-fund --no-audit
node "$racine/desktop/node_modules/electron/install.js"
test -x "$racine/desktop/node_modules/electron/dist/electron"

if (( raccourci )); then
    printf '\n== Raccourci dans le menu Applications\n'
    python3 - "$racine" "$(command -v node)" <<'PY'
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile


def valeur_desktop(valeur):
    return (valeur.replace("\\", "\\\\").replace("\n", "\\n")
            .replace("\r", "\\r").replace("\t", "\\t"))


def argument_exec(argument):
    # Exec a sa propre couche d'échappement, en plus de celle du fichier.
    argument = argument.replace("%", "%%")
    for caractere in '\\"$`':
        argument = argument.replace(caractere, "\\" + caractere)
    return valeur_desktop(f'"{argument}"')


racine = Path(sys.argv[1])
node = Path(sys.argv[2]).absolute()
exec_line = " ".join(argument_exec(str(p)) for p in (node, racine / "desktop/launch.cjs"))
icone = valeur_desktop(str(racine / "desktop/icon.ico"))
donnees = Path(os.environ.get("XDG_DATA_HOME", ""))
if not donnees.is_absolute():
    donnees = Path.home() / ".local/share"
applications = donnees / "applications"
applications.mkdir(parents=True, exist_ok=True)

cible = applications / "motivy-studio.desktop"
with NamedTemporaryFile(mode="w", encoding="utf-8", dir=applications, delete=False) as fichier:
    fichier.write(f"""[Desktop Entry]
Type=Application
Name=Motivy Studio
Comment=Montage vidéo local
Exec={exec_line}
Icon={icone}
Terminal=false
Categories=AudioVideo;Video;
StartupWMClass=motivy-studio
""")
os.chmod(fichier.name, 0o644)
Path(fichier.name).replace(cible)
print(cible)
PY
    printf '\nMotivy est installé. Ouvre Motivy Studio depuis le menu Applications.\n'
else
    printf '\nMotivy est installé. Lance-le avec npm start depuis desktop/.\n'
fi
