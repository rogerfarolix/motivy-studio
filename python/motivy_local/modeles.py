"""Modèles de carrousels et de visuels, réutilisables et partageables.

Un modèle est un fichier JSON : {id, nom, description, type (carrousel|visuel), auteur, champs, spec}.
- `champs` : ce que la personne remplit ({cle, label, defaut, type: texte|image|objet3d}) ;
- `spec`   : la demande de rendu (voir motivy_render_carousel / motivy_render_visual), avec des `{{cle}}` à remplacer.

Les modèles fournis sont dans `modeles/` du dépôt ; ceux de l'utilisateur, prioritaires, dans `~/.motivy/modeles/`.
Un modèle reçu d'une autre personne est un simple fichier JSON : il est vérifié (clés autorisées, aucun HTML,
aucun chemin de fichier) avant d'être rangé.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from . import config as _cfg

FOURNIS = Path(__file__).resolve().parents[2] / "modeles"
DOSSIER = _cfg.DOSSIER / "modeles"
TYPES = ("carrousel", "visuel")
TAILLE_MAX = 60_000
MARQUEUR = re.compile(r"\{\{\s*([a-z0-9_]+)\s*\}\}")

CLES_SLIDE = {"type", "kicker", "title", "text", "items", "chips", "stat", "cta", "objet3d", "etiquettes", "number", "photo_x"}
CLES_CARROUSEL = {"mode", "design", "slides"}
CLES_VISUEL = {"title", "subtitle", "layout", "platform", "style_slug", "cards", "bubbles", "tags", "cta", "series", "series_number",
               "objet3d", "image", "contacts", "etiquettes", "brand_title"}
CLES_CHAMP = {"cle", "label", "defaut", "type"}


def slug(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60] or "modele"


def valider(m: dict[str, Any], importe: bool = False) -> dict[str, Any]:
    """Renvoie le modèle nettoyé ou lève ValueError. `importe` : règles strictes pour un fichier venu d'ailleurs."""
    if not isinstance(m, dict):
        raise ValueError("Modèle invalide")
    if len(json.dumps(m, ensure_ascii=False)) > TAILLE_MAX:
        raise ValueError("Modèle trop gros")
    typ = m.get("type")
    if typ not in TYPES:
        raise ValueError("type : « carrousel » ou « visuel »")
    nom = str(m.get("nom") or "").strip()
    if not nom:
        raise ValueError("Le modèle a besoin d'un nom")
    champs = []
    for c in m.get("champs") or []:
        if not isinstance(c, dict) or set(c) - CLES_CHAMP or not re.fullmatch(r"[a-z0-9_]+", str(c.get("cle", ""))):
            raise ValueError("champs : {cle (a-z0-9_), label, defaut, type}")
        champs.append({"cle": c["cle"], "label": str(c.get("label") or c["cle"])[:80], "defaut": str(c.get("defaut", ""))[:300],
                       "type": c.get("type") if c.get("type") in ("texte", "image", "objet3d") else "texte"})
    spec = m.get("spec")
    if not isinstance(spec, dict):
        raise ValueError("spec manquante")
    if typ == "carrousel":
        inconnues = set(spec) - CLES_CARROUSEL
        slides = spec.get("slides")
        if inconnues or not isinstance(slides, list) or not slides:
            raise ValueError("spec carrousel : mode, slides[]" + (f" (clés refusées : {sorted(inconnues)})" if inconnues else ""))
        for s in slides:
            if not isinstance(s, dict) or set(s) - CLES_SLIDE:
                raise ValueError(f"slide : clés autorisées {sorted(CLES_SLIDE)} (pas de HTML ni de chemin)")
    else:
        inconnues = set(spec) - CLES_VISUEL
        if inconnues:
            raise ValueError(f"spec visuel : clés refusées {sorted(inconnues)}")
    texte = json.dumps(spec, ensure_ascii=False)
    if "<" in texte or ".." in texte or "file:" in texte.lower():
        raise ValueError("Le modèle ne doit contenir ni HTML ni chemin de fichier")
    if importe:
        _verifier_import(spec, champs)
    mid = slug(str(m.get("id") or nom))
    return {"id": mid, "nom": nom[:80], "description": str(m.get("description") or "")[:400], "type": typ,
            "auteur": str(m.get("auteur") or "")[:80], "champs": champs, "spec": spec}


CHEMIN = re.compile(r"^\s*([A-Za-z]:[\\/]|\\\\|/[^/\s]+/|~[\\/])")


def _verifier_import(spec: dict[str, Any], champs: list[dict[str, Any]]) -> None:
    """Règles d'un modèle venu d'ailleurs : aucun chemin de fichier, ni dans la spec ni dans les valeurs par défaut.

    Une image (`image` d'un visuel) ne peut être qu'un champ à remplir ({{cle}}) : sinon un modèle partagé pourrait
    copier dans le rendu une image de l'ordinateur de la personne qui l'utilise.
    """
    def chaines(v: Any):
        if isinstance(v, str):
            yield v
        elif isinstance(v, list):
            for x in v:
                yield from chaines(x)
        elif isinstance(v, dict):
            for x in v.values():
                yield from chaines(x)

    for t in chaines(spec):
        if CHEMIN.match(t):
            raise ValueError("Un modèle importé ne doit contenir aucun chemin de fichier")
    image = spec.get("image")
    if image not in (None, "") and not (isinstance(image, str) and MARQUEUR.fullmatch(image.strip())):
        raise ValueError("image : un modèle importé ne peut demander qu'un champ à remplir, par exemple {{photo}}")
    for c in champs:
        d = c["defaut"]
        if c["type"] == "image":
            c["defaut"] = ""
        elif "<" in d or ".." in d or "file:" in d.lower() or CHEMIN.match(d):
            raise ValueError(f"champ {c['cle']} : valeur par défaut refusée (ni HTML ni chemin de fichier)")


def _fichiers():
    for racine, origine in ((DOSSIER, "perso"), (FOURNIS, "fourni")):
        if racine.is_dir():
            for f in sorted(racine.glob("*.json")):
                yield f, origine


def lister() -> list[dict[str, Any]]:
    vus, out = set(), []
    for f, origine in _fichiers():
        try:
            m = valider(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
        if m["id"] in vus:
            continue
        vus.add(m["id"])
        out.append({**m, "origine": origine})
    return out


def charger(mid: str) -> dict[str, Any]:
    for m in lister():
        if m["id"] == mid:
            return m
    raise ValueError(f"Modèle introuvable : {mid}")


def _remplir(v: Any, valeurs: dict[str, str]) -> Any:
    if isinstance(v, str):
        return MARQUEUR.sub(lambda g: str(valeurs.get(g.group(1), "")), v)
    if isinstance(v, list):
        return [_remplir(x, valeurs) for x in v]
    if isinstance(v, dict):
        return {k: _remplir(x, valeurs) for k, x in v.items()}
    return v


def appliquer(mid: str, valeurs: dict[str, str] | None = None) -> tuple[str, dict[str, Any]]:
    """(type, demande de rendu) avec les valeurs saisies, les valeurs par défaut pour le reste."""
    m = charger(mid)
    vals = {c["cle"]: c["defaut"] for c in m["champs"]}
    vals.update({k: str(v) for k, v in (valeurs or {}).items() if k in vals})
    spec = _remplir(m["spec"], vals)
    if m["type"] == "visuel":
        spec = {k: v for k, v in spec.items() if v not in ("", [], None)}
    else:
        for s in spec.get("slides", []):
            for k in [k for k, v in s.items() if v in ("", [], None)]:
                del s[k]
    return m["type"], spec


def enregistrer(m: dict[str, Any], importe: bool = False) -> dict[str, Any]:
    propre = valider(m, importe)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    (DOSSIER / f"{propre['id']}.json").write_text(json.dumps(propre, ensure_ascii=False, indent=2), encoding="utf-8")
    return propre


def importer(contenu: str) -> dict[str, Any]:
    try:
        m = json.loads(contenu)
    except ValueError as exc:
        raise ValueError("Ce fichier n'est pas un modèle Motivy (JSON invalide)") from exc
    return enregistrer(m, importe=True)


def supprimer(mid: str) -> None:
    f = DOSSIER / f"{slug(mid)}.json"
    if not f.exists():
        raise ValueError("Seuls tes propres modèles peuvent être supprimés")
    f.unlink()
