"""Profils créateurs : liste, enregistrement et assistant de création (questions en français).

  python -m motivy_local.profils creer      # assistant en ligne de commande
  python -m motivy_local.profils lister

Le même enregistrement est exposé à Claude Code, Antigravity et Grok Build (outils MCP motivy_list_profiles et
motivy_save_profile) : l'IA mène l'entretien dans le chat, éventuellement après avoir analysé 2 ou 3 vidéos de
référence, puis enregistre le profil et son guide de plans.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from . import config as _cfg

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "publisher" / "videos"))
import profil as _moteur

DOSSIER = _cfg.DOSSIER / "profils"
COULEUR = re.compile(r"^#[0-9a-fA-F]{6}$")

GUIDE_MODELE = """# Guide de plans : {nom}

Ce guide est lu par l'IA avant chaque montage. Écris-le comme tu l'expliquerais à un monteur.

## Ce que je veux
- {aime}

## Ce que je refuse
- {refuse}

## Rythme
- Un visuel toutes les 5 à 8 secondes, sur les phrases qui s'y prêtent.
- Je reste à l'écran : pas plus de {part} % de la vidéo en scènes plein écran, {max_s} s maximum chacune.

## Références
- {references}
"""


def slug(texte: str) -> str:
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-") or "profil"


def lister() -> list[dict[str, Any]]:
    return [{"nom": n, "dossier": d, "profil": _moteur.charger(n)} for n, d in _moteur.lister().items()]


def valider(p: dict[str, Any]) -> list[str]:
    err = []
    for k, v in (p.get("couleurs") or {}).items():
        if k != "halo" and not COULEUR.match(str(v)):
            err.append(f"couleur « {k} » : format #rrggbb attendu, pas {v!r}")
    st = (p.get("sous_titres") or {}).get("style")
    if st and st not in ("cou", "cote", "deux_cotes"):
        err.append("sous_titres.style : « cou », « cote » ou « deux_cotes »")
    r = p.get("regles") or {}
    if "zoom_max" in r and not 1.0 <= float(r["zoom_max"]) <= 2.0:
        err.append("regles.zoom_max entre 1.0 et 2.0")
    if "habillage_max_part" in r and not 0 < float(r["habillage_max_part"]) <= 1:
        err.append("regles.habillage_max_part entre 0 et 1")
    return err


def enregistrer(nom: str, profil: dict[str, Any], guide: str = "") -> dict[str, Any]:
    """Écrit ~/.motivy/profils/<nom>/profil.json (+ guide.md). Les clés absentes gardent les valeurs par défaut."""
    erreurs = valider(profil)
    if erreurs:
        raise ValueError("Profil refusé : " + " ; ".join(erreurs))
    d = DOSSIER / slug(nom)
    (d / "avatar").mkdir(parents=True, exist_ok=True)
    propre = {k: v for k, v in profil.items() if not k.startswith("_")}
    propre.setdefault("nom", nom)
    (d / "profil.json").write_text(json.dumps(propre, ensure_ascii=False, indent=2), encoding="utf-8")
    if guide.strip():
        (d / "guide.md").write_text(guide.strip() + "\n", encoding="utf-8")
    return {"nom": d.name, "dossier": str(d), "profil": _moteur.charger(d.name)}


def _q(question: str, defaut: str = "") -> str:
    r = input(f"{question}{f' [{defaut}]' if defaut else ''} : ").strip()
    return r or defaut


def assistant() -> None:
    print("Création de ton profil Motivy : 10 questions, Entrée pour garder la valeur proposée.\n")
    nom = _q("1. Ton nom (affiché en fin de vidéo)")
    signature = _q("2. Ta signature (site ou @compte)", "")
    principale = _q("3. Ta couleur principale (#rrggbb)", "#111111")
    accent = _q("4. Ta couleur d'accent sur fond sombre (#rrggbb)", "#ffffff")
    st = _q("5. Sous-titres : « cou » (centrés sous le menton) ou « cote » (à côté de la tête)", "cou")
    oblique = _q("6. Textes ou éléments penchés autorisés ? (oui/non)", "non").lower().startswith("o")
    zoom = _q("7. Zoom maximum sur ton visage (1.0 = aucun, 1.26 = léger)", "1.26")
    emojis = _q("8. Nombre maximum d'animations d'emojis par vidéo", "5")
    part = _q("9. Part maximum de la vidéo en scènes plein écran (en %)", "50")
    aime = _q("10. Ce que tu aimes voir dans tes montages (une phrase)", "des illustrations et des maquettes animées")
    refuse = _q("    Et ce que tu refuses (une phrase)", "les effets agressifs")
    p = {"nom": nom, "signature": signature,
         "couleurs": {"principale": principale, "accent": accent, "fond": "#ffffff", "sombre": "#0a0a0a",
                      "halo": "rgba(255,255,255,.06)"},
         "sous_titres": {"style": st, "y": None},
         "regles": {"oblique": oblique, "zoom_max": float(zoom), "emojis_max": int(emojis),
                    "habillage_max_s": 10, "habillage_max_part": int(part) / 100}}
    guide = GUIDE_MODELE.format(nom=nom or "moi", aime=aime, refuse=refuse, part=part, max_s=10,
                                references="(liens de 2 ou 3 vidéos dont tu aimes le style)")
    r = enregistrer(nom or "moi", p, guide)
    print(f"\nProfil enregistré : {r['dossier']}")
    print("Ajoute tes sprites d'avatar dans avatar/ (closed, ah, oh, ee, shock en .png) si tu en as.")
    print(f"Pour l'utiliser par défaut : profil = \"{r['nom']}\" dans {_cfg.FICHIER}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "creer":
        assistant()
    else:
        for x in lister():
            print(f"{x['nom']}\t{x['dossier']}")
