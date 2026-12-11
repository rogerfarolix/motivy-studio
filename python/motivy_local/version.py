"""Version de Motivy et vérification des mises à jour.

La version vient du fichier VERSION à la racine du dépôt (une seule source pour l'application, le serveur et le
site). La dernière version publiée est lue sur GitHub (releases), au plus une fois toutes les 6 heures ; sans
connexion, l'application continue normalement.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import config as _cfg

RACINE = Path(__file__).resolve().parents[2]
DEPOT = "rogerfarolix/motivy-studio"
CACHE = _cfg.DOSSIER / "mise_a_jour.json"


def actuelle() -> str:
    f = RACINE / "VERSION"
    return f.read_text(encoding="utf-8").strip() if f.exists() else "0.0.0"


def _tuple(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) or (0,)


def derniere(forcer: bool = False) -> dict:
    """{version, notes, url} de la dernière release GitHub, ou {} si inconnue (hors ligne, dépôt privé...)."""
    try:
        c = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    except (OSError, ValueError):
        c = {}
    if not forcer and c.get("verifie", 0) > time.time() - 6 * 3600:
        return c.get("release", {})
    release = {}
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{DEPOT}/releases/latest",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "motivy"})
        d = json.loads(urllib.request.urlopen(req, timeout=8).read())
        release = {"version": d.get("tag_name", "").lstrip("v"), "notes": (d.get("body") or "")[:4000],
                   "url": d.get("html_url", ""), "date": d.get("published_at", "")}
    except Exception:
        release = c.get("release", {})
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"verifie": time.time(), "release": release}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return release


def etat(forcer: bool = False) -> dict:
    v, r = actuelle(), derniere(forcer)
    nouvelle = bool(r.get("version")) and _tuple(r["version"]) > _tuple(v)
    return {"version": v, "derniere": r.get("version", ""), "nouvelle": nouvelle, "notes": r.get("notes", ""),
            "url": r.get("url", ""), "git": (RACINE / ".git").exists(), "deb": _cfg.PAQUET_DEB,
            "mise_a_jour_integree": sys.platform == "win32"}


def lancer_mise_a_jour() -> dict:
    """Ouvre le script de mise à jour dans une fenêtre visible (git pull + dépendances). L'utilisateur relance
    ensuite Motivy."""
    if _cfg.PAQUET_DEB:
        raise RuntimeError("Installe le nouveau paquet .deb pour mettre Motivy à jour.")
    if sys.platform != "win32":
        raise RuntimeError("Depuis le dépôt, lance git pull --ff-only puis bash installateur/installer.sh.")
    script = RACINE / "installateur" / "mettre_a_jour.ps1"
    if not script.exists():
        raise RuntimeError("Script de mise à jour introuvable.")
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                     cwd=str(RACINE), creationflags=subprocess.CREATE_NEW_CONSOLE)
    return {"lance": True}
