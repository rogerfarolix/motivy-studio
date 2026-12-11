"""Profil créateur : tout ce qui fait le style d'un créateur, au lieu de valeurs codées en dur dans le moteur.

Un profil est un dossier `profils/<nom>/` (fourni en exemple dans le dépôt) ou `~/.motivy/profils/<nom>/` (ceux de
l'utilisateur, prioritaires) qui contient :
  - profil.json : couleurs, sous-titres, règles, avatar, sons (voir DEFAUT ci-dessous pour toutes les clés) ;
  - guide.md    : le guide de plans (rythme, types de scènes, ce que le créateur aime ou refuse), lu par l'IA ;
  - avatar/     : facultatif, sprites closed, ah, oh, ee, shock (.png) de l'avatar animé.
Un projet choisit son profil avec "profil": "<nom>". Sans profil : DEFAUT (sobre, noir et blanc).
"""
import copy
import json
import os
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINES = [Path(os.environ.get('MOTIVY_HOME') or Path.home() / '.motivy') / 'profils', ICI.parents[1] / 'profils']


def asset(categorie, nom):
    fichier = ICI / 'assets' / categorie / nom
    donnees = os.environ.get('MOTIVY_DATA_DIR')
    if fichier.exists() or not donnees:
        return fichier
    return Path(donnees) / 'assets' / categorie / nom


DEFAUT = {
    'nom': '',
    'signature': '',
    'couleurs': {'principale': '#111111', 'accent': '#ffffff', 'fond': '#ffffff', 'sombre': '#0a0a0a',
                 'halo': 'rgba(255,255,255,.06)'},
    'sous_titres': {'style': 'cou', 'y': None},          # cou | cote | deux_cotes ; y en px pour forcer la hauteur
    'visage': {'rapport_tete': 1.45},                    # hauteur de la tête / largeur (place des sous-titres « cou »)
    'regles': {'oblique': False,                         # texte ou élément penché autorisé ?
               'zoom_max': 1.26,                         # pas de zoom plus serré que ça sur le visage
               'emojis_max': 5,                          # animations d'emojis par vidéo (un groupe compte pour 1)
               'habillage_max_s': 10,                    # durée max d'une scène plein écran
               'habillage_max_part': 0.5,                # part max de la vidéo couverte par des scènes plein écran
               'scenes_icones_max': 99,                  # scènes blanches à icônes au trait par vidéo (exemple strict : 1)
               'plans_reels_min': 0},                    # vrais plans minimum (exemple strict : 2)
    'flou_fond': 'auto',                                 # auto | 0 | force (sigma)
    'sons': 'externe',                                   # externe (vrais sons via real-sfx) | interne (synthétisés)
    'avatar': 'avatar',                                  # dossier des sprites, relatif au profil
    'voix': 'pro',
}


def _fusion(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _fusion(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def dossier(nom):
    for r in RACINES:
        if nom and (r / nom / 'profil.json').exists():
            return r / nom
    return None


def charger(nom=None):
    """Profil fusionné avec DEFAUT ; ajoute '_dossier' (chemin) et '_guide' (texte du guide.md, s'il existe)."""
    d = dossier(nom)
    p = _fusion(DEFAUT, json.loads((d / 'profil.json').read_text(encoding='utf-8')) if d else {})
    p['_dossier'] = str(d) if d else ''
    g = d / 'guide.md' if d else None
    p['_guide'] = g.read_text(encoding='utf-8') if g and g.exists() else ''
    return p


def palette(p):
    """Les couleurs du profil au format attendu par le calque."""
    c = p['couleurs']
    return dict(couleur=c['principale'], accent=c['accent'], fond=c['fond'], sombre=c['sombre'], halo=c['halo'])


def avatar(p):
    if not p.get('_dossier'):
        return None
    d = Path(p['_dossier']) / p.get('avatar', 'avatar')
    return d if (d / 'closed.png').exists() else None


def lister():
    vus = {}
    for r in RACINES:
        if r.exists():
            for d in sorted(r.iterdir()):
                if (d / 'profil.json').exists() and d.name not in vus:
                    vus[d.name] = str(d)
    return vus
