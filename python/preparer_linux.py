"""Prépare le moteur du paquet Linux dans le cache de l’utilisateur."""
import fcntl
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
REQUIREMENTS = APP / "requirements.txt"
ROUES = APP / "wheels"
NAVIGATEUR_EMBARQUE = (APP.parent / "chromium").is_dir()


def empreinte_systeme() -> str:
    contenu = REQUIREMENTS.read_bytes()
    if ROUES.is_dir():
        contenu += (ROUES / "SHA256SUMS").read_bytes()
    return f"{sys.implementation.cache_tag}:{hashlib.sha256(contenu).hexdigest()[:16]}"


def moteur_systeme() -> Path | None:
    """Moteur installé avec le paquet (apt, dnf) : prêt, aucun téléchargement au lancement."""
    python = APP.parent / "venv/bin/python"
    pret = APP.parent / "venv/.pret"
    try:
        if python.is_file() and pret.read_text(encoding="utf-8") == empreinte_systeme():
            return python
    except OSError:
        pass
    return None


def installer_systeme() -> None:
    """Appelé à l'installation du paquet : crée le moteur Python et Chromium dans le dossier de l'application."""
    racine = APP.parent
    venv = racine / "venv"
    navigateur = racine / "chromium"
    if moteur_systeme() is not None and navigateur.is_dir():
        print("Motivy Studio : moteur déjà prêt.", flush=True)
        return
    if venv.exists():
        shutil.rmtree(venv)
    print("Motivy Studio : préparation du moteur (une seule fois, quelques minutes)…", flush=True)
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    python = venv / "bin/python"
    options = ["--no-index", "--find-links", str(ROUES)] if ROUES.is_dir() else []
    subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check", "--retries", "10",
                    "--timeout", "120", *options, "-r", str(REQUIREMENTS)], check=True)
    if not navigateur.is_dir():
        provisoire = racine / "chromium.tmp"
        shutil.rmtree(provisoire, ignore_errors=True)
        env = {**os.environ, "PLAYWRIGHT_BROWSERS_PATH": str(provisoire)}
        subprocess.run([str(python), "-m", "playwright", "install", "chromium", "--only-shell"], env=env, check=True)
        provisoire.rename(navigateur)
    (venv / ".pret").write_text(empreinte_systeme(), encoding="utf-8")
    print("Motivy Studio : moteur prêt.", flush=True)


def preparer() -> Path:
    if (systeme := moteur_systeme()) is not None:
        return systeme
    xdg = Path(os.environ.get("XDG_CACHE_HOME", ""))
    cache = (xdg if xdg.is_absolute() else Path.home() / ".cache") / "motivy-studio"
    cache.mkdir(parents=True, exist_ok=True)
    contenu = REQUIREMENTS.read_bytes() + bytes([NAVIGATEUR_EMBARQUE])
    if ROUES.is_dir():
        contenu += (ROUES / "SHA256SUMS").read_bytes()
    empreinte = hashlib.sha256(contenu).hexdigest()[:16]
    venv = cache / f"python-{sys.implementation.cache_tag}-{empreinte}"
    python = venv / "bin/python"
    pret = venv / ".pret"
    with (cache / "installation.lock").open("a") as verrou:
        fcntl.flock(verrou, fcntl.LOCK_EX)
        if pret.is_file() and python.is_file():
            return python
        if venv.exists():
            shutil.rmtree(venv)
        with (cache / "installation.log").open("w", encoding="utf-8") as journal:
            try:
                subprocess.run([sys.executable, "-m", "venv", str(venv)], stdout=journal, stderr=journal, check=True)
                options = ["--no-index", "--find-links", str(ROUES)] if ROUES.is_dir() else []
                subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check",
                                "--retries", "10", "--timeout", "120", *options, "-r", str(REQUIREMENTS)],
                               stdout=journal, stderr=journal, check=True)
                if not NAVIGATEUR_EMBARQUE:
                    subprocess.run([str(python), "-m", "playwright", "install", "chromium", "--only-shell"],
                                   stdout=journal, stderr=journal, check=True)
            except subprocess.CalledProcessError as erreur:
                aide = "" if NAVIGATEUR_EMBARQUE else " Vérifie ta connexion puis relance Motivy."
                raise RuntimeError(f"Préparation du moteur interrompue.{aide} Journal : {journal.name}") from erreur
        pret.touch()
    return python


if __name__ == "__main__":
    if sys.argv[1:] == ["--systeme"]:
        try:
            installer_systeme()
        except (OSError, subprocess.CalledProcessError) as erreur:
            sys.exit(f"Préparation du moteur interrompue : {erreur}")
        sys.exit(0)
    try:
        interpreteur = preparer()
    except (OSError, RuntimeError) as erreur:
        sys.exit(str(erreur))
    if sys.argv[1:] == ["--mcp"]:
        os.execv(interpreteur, [str(interpreteur), "-u", str(APP / "motivy_mcp.py")])
    print(interpreteur)
