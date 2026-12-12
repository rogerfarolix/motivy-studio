"""Projet d'exemple : essayer Motivy sans filmer.

  python scripts/exemple.py            télécharge le rush d'exemple (une fois), puis fait le montage complet en 16:9
  python scripts/exemple.py --plan     prépare seulement le projet (pour le confier à ton IA ou le modifier)

Le rush (38 secondes, extrait d'une vidéo de Roger Gnanih sur la prospection) est attaché à une version GitHub, pas
au dépôt, pour qu'il reste léger. Il est vérifié par son empreinte SHA-256. Tout est rangé dans ~/.motivy/exemple
(ou $MOTIVY_HOME/exemple) ; la vidéo montée sort dans ~/.motivy/exemple/rendus/exemple.mp4.
"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
MODELE = RACINE / "exemple" / "projet.json"
RUSH_URL = "https://github.com/rogerfarolix/motivy-studio/releases/download/exemple-1/exemple-rush.mp4"
RUSH_SHA256 = "6db6159df36733c15a89638c60182ce7cc562ece9e46d6d7cece0cab76bbef55"
DOSSIER = Path(os.environ.get("MOTIVY_HOME") or Path.home() / ".motivy") / "exemple"


def telecharger() -> None:
    rush = DOSSIER / "rush.mp4"
    if rush.exists() and hashlib.sha256(rush.read_bytes()).hexdigest() == RUSH_SHA256:
        return
    DOSSIER.mkdir(parents=True, exist_ok=True)
    print(f"Téléchargement du rush d'exemple (9 Mo) : {RUSH_URL}", flush=True)
    with urllib.request.urlopen(urllib.request.Request(RUSH_URL, headers={"User-Agent": "motivy"}), timeout=300) as r:
        donnees = r.read()
    empreinte = hashlib.sha256(donnees).hexdigest()
    if empreinte != RUSH_SHA256:
        sys.exit(f"Empreinte inattendue ({empreinte}) : fichier refusé.")
    rush.write_bytes(donnees)


def preparer() -> Path:
    p = json.loads(MODELE.read_text(encoding="utf-8"))
    d = DOSSIER.as_posix()
    p["travail"] = f"{d}/work"
    p["sortie"] = f"{d}/rendus/exemple.mp4"
    p["face"]["source"] = f"{d}/rush.mp4"
    projet = DOSSIER / "projet.json"
    projet.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    return projet


def main() -> None:
    telecharger()
    projet = preparer()
    print(f"Projet prêt : {projet}")
    if "--plan" in sys.argv:
        print("Demande à ton IA : « monte le projet d'exemple de Motivy », ou lance ce script sans --plan.")
        return
    moteur = RACINE / "publisher" / "videos"
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    subprocess.run([sys.executable, "-X", "utf8", str(moteur / "tuto_vertical.py"), str(projet)], cwd=RACINE, env=env, check=True)
    print(f"\nVidéo montée : {DOSSIER / 'rendus' / 'exemple.mp4'}")


if __name__ == "__main__":
    main()
