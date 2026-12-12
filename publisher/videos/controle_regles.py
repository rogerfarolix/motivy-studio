"""Contrôle automatique des règles de le créateur, AVANT le rendu. Bloque (code de sortie 1) si une règle est violée.
Usage : python publisher/videos/controle_regles.py <projet.json>
Un agent ne peut pas « déclarer » une règle respectée : ce script la vérifie.

  1. noyau du calque intact (empreinte parole_overlay.noyau.sha256 ; seule la ZONE AGENT peut changer) ;
  2. aucun emoji ni tiret cadratin (projet et zone agent) ;
  3. palette noir et blanc par défaut, sous-titres « cote », voix « pro », pas de zoom rapproché, seuil -50 ;
  4. scènes existantes ; scènes agent : texte >= 34 px, pas de couleur en dur, fond opaque ;
  5. chiffres affichés réellement dits par le créateur (ou évènement avec "source") ;
  6. capture de commentaire passée par capture_commentaire.py (*_floute.png) ;
  7. types d'évènements connus, fichiers médias réellement présents, objets détourés (*_detoure.png) ;
  7 bis. animations Lottie (scène anim) : .json passé par lottie_prendre.py, noir et blanc, sans texte ;
  7 ter. emojis animés : 5 maximum (un groupe compte pour 1, choix de le créateur du 01/12/2026), en code hexadécimal ; mots derrière la tête : 2 lignes de 2 mots ;
  8. le créateur reste à l'écran : habillages plein écran <= 50 % de la durée, chacun <= 10 s."""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ICI = Path(__file__).resolve().parent
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿⭐⭕⌀-⏿—]')
ZONE = re.compile(r'/\* ===== ZONE AGENT : DEBUT =====(.*?)/\* ===== ZONE AGENT : FIN ===== \*/', re.S)
NE_PAS_LIRE = ('de', 'a', 'emoji', 'lottie', 'media', 'icone', 'logo', 'reperes_mots', 'type', 'scene', 'media', 'medias', 'son', 'son_repere', 'source',
               'points', 'etapes', 'max', 'depart', 'decimales', 'duree_compte', 'duree_trace', 'reflet', 'anneau', 'fort', 'taille', 'emojis', 'position', 'icone3d', 'mots', 'caractere', 'jusqu_a')
erreurs, avis = [], []
cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
import profil as _pr
PROF = _pr.charger(cfg.get('profil'))
REG = PROF['regles']
html = (ICI / cfg.get('calque', 'parole_overlay.html')).read_text(encoding='utf-8')
zone = ZONE.search(html)
agent = zone.group(1) if zone else ''
noyau = ZONE.sub('', html)

# 1. noyau
empreinte = ICI / (Path(cfg.get('calque', 'parole_overlay.html')).stem + '.noyau.sha256')  # chaque calque a son verrou
if not empreinte.exists():
    empreinte = ICI / 'parole_overlay.noyau.sha256'
if hashlib.sha256(noyau.encode('utf-8')).hexdigest() != empreinte.read_text().strip():
    erreurs.append('Le noyau de parole_overlay.html a été modifié. Remets-le (copie : parole_overlay.noyau.html) et '
                   'ajoute tes scènes uniquement dans la ZONE AGENT (SC_AGENT / ANIM_AGENT).')

# 2. emojis / tirets cadratins
for nom, txt in (('projet JSON', json.dumps(cfg, ensure_ascii=False)), ('zone agent', agent)):
    t = sorted(set(EMOJI.findall(txt)))
    if t:
        erreurs.append(f'{nom} : emoji ou tiret cadratin interdit : {" ".join(t)}')

# 3. réglages
valide = cfg.get('palette_validee')
if cfg.get('palette') not in (None, 'nb', 'profil', cfg.get('profil')) and not valide:
    erreurs.append(f'palette « {cfg.get("palette")} » : les couleurs viennent du profil (ou « nb »).')
for k in ('couleur', 'accent', 'fond', 'sombre', 'halo'):
    if cfg.get(k) and not valide:
        erreurs.append(f'"{k}" défini à la main ({cfg[k]}) : interdit sans validation de le créateur.')
if cfg.get('sous_titres', 'cote') not in ('cou', 'cote', 'deux_cotes'):
    erreurs.append('"sous_titres" doit être « cou », « cote » ou « deux_cotes » (style validé).')
if cfg.get('voix_filtre') not in ('pro', 'douce'):  # « douce » : rush capté de loin (choix de le créateur du 08/12/2026)
    erreurs.append('"voix_filtre" doit être « pro » ou « douce ».')
face = cfg.get('face', {})
if max(face.get('zoom', [1.12, 1.26])) > REG['zoom_max']:
    erreurs.append(f'zoom {face.get("zoom")} : pas de zoom rapproché (max 1.26).')
if face.get('seuil_db', -50) != 'auto' and face.get('seuil_db', -50) > -48:
    erreurs.append(f'seuil_db {face.get("seuil_db")} : trop haut, coupe les fins de mots (-50).')
for p in cfg.get('parties', []):  # débit plus vif sur certains passages (demande de le créateur du 08/12/2026) : léger seulement
    for acc in p.get('accelerer', []):
        if len(acc) != 3 or not 1.0 <= float(acc[2]) <= 1.10:
            erreurs.append(f'accelerer {acc} : [« de », « a », vitesse] avec une vitesse entre 1,00 et 1,10 (voix naturelle).')
if any(p.get('punchs') for p in cfg.get('parties', [])):
    erreurs.append('"punchs" (zooms rapprochés) interdits.')

if not cfg.get('script') and cfg.get('face'):
    erreurs.append('"script" absent : colle le texte du téléprompteur dans le projet, puis lance reprises.py '
                   '(détection des reprises et doublons).')

# 4. scènes
connues = set(re.findall(r'^ ([a-z_0-9]+):e=>', noyau, re.M)) | set(re.findall(r'SC_AGENT\.([a-z_0-9]+)\s*=', agent))
for p in cfg.get('parties', []):
    for e in p.get('evenements', []):
        if e.get('type') == 'maquette' and e.get('scene') not in connues:
            erreurs.append(f'scène inconnue : {e.get("scene")}')
petits = [int(x) for x in re.findall(r'font:[^;"`]*?(\d+)px', agent) if int(x) < 34]
if petits:
    erreurs.append(f'zone agent : texte de {min(petits)} px (minimum 34 px).')
couleurs = sorted(set(re.findall(r'#[0-9a-fA-F]{3,6}\b|rgba?\((?!0,0,0|255,255,255)[^)]*\)', agent)))
if couleurs:
    erreurs.append(f'zone agent : couleurs en dur {couleurs} : utiliser var(--k), var(--c), var(--b).')
if re.search(r'backdrop-filter|transparent', agent):
    erreurs.append('zone agent : fond transparent interdit (le visage ne doit pas apparaître derrière une maquette).')

# 5. chiffres inventés
tr = Path(cfg['travail']) / 'transcript.json'
if tr.exists():
    dit = re.sub(r'[\s  .]', '', ' '.join(w['word'] for w in json.loads(tr.read_text(encoding='utf-8'))['words']))
    for p in cfg.get('parties', []):
        for e in p.get('evenements', []) + ([p] if p.get('fin') else []):
            if e.get('source'):
                continue
            def textes(v):  # seuls les textes affichés (pas les durées, positions, repères)
                if isinstance(v, str):
                    return [v]
                if isinstance(v, list):
                    return sum((textes(x) for x in v), [])
                if isinstance(v, dict):
                    return sum((textes(x) for x in v.values()), [])
                return []
            visible = ' '.join(textes({k: v for k, v in e.items() if k not in NE_PAS_LIRE}))
            for n in set(re.findall(r'\d[\d\s  .]*\d|\d\d', visible)):
                nn = re.sub(r'[\s  .]', '', n)
                if nn not in dit:
                    erreurs.append(f'chiffre « {n.strip()} » affiché ({e.get("scene") or e.get("type", "fin")}) mais jamais dit : '
                                   'le retirer, ou ajouter "source" (vérifiée) à l\'évènement.')
else:
    avis.append('transcription absente : contrôle des chiffres non fait.')

# 6. captures de commentaires
for p in cfg.get('parties', []):
    for e in p.get('evenements', []):
        if e.get('type') == 'commentaire' and not str(cfg.get('medias', {}).get(e.get('media'), '')).endswith('_floute.png'):
            erreurs.append('capture de commentaire non traitée : utilise capture_commentaire.py (recadrage + floutage), '
                           'puis regarde l\'aperçu.')

# 7. types, fichiers, objets
TYPES = {'kinetic', 'maquette', 'plan', 'commentaire', 'cta', 'fin', 'sujet', 'derriere', 'emoji', 'avatar'}
LIBRES = ('domaine public', 'cc0', 'pexels', 'pixabay', 'unsplash', 'roger')
nb_emoji = 0
for p in cfg.get('parties', []):
    for e in p.get('evenements', []):
        if e.get('type') not in TYPES:
            erreurs.append(f'type d’évènement inconnu : {e.get("type")} (connus : {", ".join(sorted(TYPES))}).')
        if e.get('type') == 'emoji':
            nb_emoji += 1
            for code in [x.get('emoji') for x in e['emojis']] if e.get('emojis') else [e.get('emoji', '')]:  # groupe = 1 animation
              if not re.fullmatch(r'[0-9a-f]{4,5}(_[0-9a-f]{4,5})*', str(code)):
                erreurs.append(f'emoji : code Unicode en hexadécimal attendu (ex. "1f60a"), pas {code!r}.')
        if e.get('type') == 'derriere':
            lignes_d = str(e.get('texte', '')).split('|')
            if len(lignes_d) > 2 or any(len(x.split()) > 2 for x in lignes_d):
                erreurs.append(f'derriere « {e.get("texte")} » : 2 lignes de 2 mots maximum (ex. "ZÉRO|STUDIO").')
        if e.get('scene') == 'objets':
            for it in e.get('items', []):
                if not isinstance(it, dict) or 'icone' in it or 'logo' in it or 'icone3d' in it:  # icone3d : Fluent Emoji 3D, licence MIT
                    continue
                m = cfg.get('medias', {}).get(it.get('media'), '')
                if not str(m).endswith('_detoure.png'):
                    erreurs.append(f'objets : « {it.get("t")} » : image passée par detourer.py (*_detoure.png) ou "icone".')
                if not any(x in str(it.get('licence', '')).lower() for x in LIBRES):
                    erreurs.append(f'objets : « {it.get("t")} » : "licence" libre obligatoire (domaine public, CC0, Pexels, '
                                   'Pixabay, Unsplash, photo de le créateur). Sinon une "icone".')
        if e.get('scene') == 'anim':
            m = Path(str(cfg.get('medias', {}).get(e.get('lottie'), '')))
            if m.suffix != '.json' or not m.exists():
                erreurs.append(f'anim : "lottie" doit pointer vers un .json passé par lottie_prendre.py ({m}).')
            else:
                lt, sat = m.read_text(encoding='utf-8'), 0.0
                for r, g, b in re.findall(r'"c":\{[^{}]*?"k":\[([\d.]+),([\d.]+),([\d.]+)', lt):
                    sat = max(sat, max(map(float, (r, g, b))) - min(map(float, (r, g, b))))
                if sat > 0.25 and not valide:
                    erreurs.append(f'anim {m.name} : couleurs vives : relancer lottie_prendre.py avec --nb.')
                if '"ty":5' in lt:
                    erreurs.append(f'anim {m.name} : contient du texte (souvent en anglais) : choisir une autre animation.')
# 7 quater. illustrations réelles (choix de le créateur du 01/12/2026) : UNE seule scène blanche à icônes au trait par vidéo,
# le reste en vrais plans (Mixkit, Pixabay, captures) et en emojis ou icônes 3D ; au moins 2 vrais plans par vidéo
SCENES_ICONES_MAX, PLANS_REELS_MIN = REG.get('scenes_icones_max', 1), REG.get('plans_reels_min', 2)
evs_tous = [e for p in cfg.get('parties', []) for e in p.get('evenements', [])]
icones = [e for e in evs_tous if e.get('type') == 'maquette' and e.get('scene') == 'objets'
          and any(isinstance(i, dict) and ('icone' in i or 'logo' in i) for i in e.get('items', []))]
if len(icones) > SCENES_ICONES_MAX:
    erreurs.append(f'{len(icones)} scènes blanches à icônes au trait ({", ".join(repr(e.get("titre", "")) for e in icones)}) : '
                   f'{SCENES_ICONES_MAX} maximum. Remplacer les autres par de vrais plans (stock_pixabay.py, Mixkit, capture_web.py) '
                   'ou des emojis animés / icônes 3D ("icone3d").')
plans = [e for e in evs_tous if e.get('type') == 'plan']
if cfg.get('face') and len(plans) < PLANS_REELS_MIN:
    erreurs.append(f'{len(plans)} vrai(s) plan(s) : {PLANS_REELS_MIN} minimum par vidéo (plans vidéo Mixkit ou Pixabay en carte, '
                   'captures de site en navigateur ou téléphone).')
if nb_emoji > REG['emojis_max']:
    erreurs.append(f'{nb_emoji} emojis : 3 maximum (pas envahissant).')
for k, m in cfg.get('medias', {}).items():
    if not Path(m).exists():
        erreurs.append(f'média « {k} » introuvable : {m} (lancer depuis la racine du dépôt).')

# 8. part de l'écran couverte par les habillages plein écran
def nm(x):
    x = unicodedata.normalize('NFD', x.lower())
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in x if unicodedata.category(c) != 'Mn'))
if tr.exists():
    W = json.loads(tr.read_text(encoding='utf-8'))['words']
    def cherche(txt, depuis, fin):
        toks = [nm(x) for x in str(txt).split() if nm(x)]
        for i in range(depuis, len(W) - len(toks) + 1):
            if all(nm(W[i + j]['word']).startswith(toks[j]) for j in range(len(toks))):
                return i, (W[i + len(toks) - 1]['end'] if fin else W[i]['start'])
        return depuis, None
    pos, couvert = 0, 0.0
    for p in cfg.get('parties', []):
        for e in p.get('evenements', []):
            if e.get('type') not in ('maquette', 'plan', 'commentaire', 'kinetic') or not isinstance(e.get('de'), str):
                continue
            pos, t0 = cherche(e['de'], pos, False)
            _, t1 = cherche(e.get('a', e['de']), pos, True)
            if t0 is None or t1 is None:
                avis.append(f'repère introuvable pour {e.get("scene") or e["type"]} : « {e["de"]} » / « {e.get("a")} ».')
                continue
            if t1 - t0 > REG['habillage_max_s'] + 0.5:
                erreurs.append(f'{e.get("scene") or e["type"]} « {e["de"]} » dure {t1 - t0:.1f} s : 10 s maximum, le créateur doit revenir à l’écran.')
            couvert += max(0, t1 - t0)
    total = W[-1]['end'] - W[0]['start']
    if total and couvert / total > REG['habillage_max_part']:
        erreurs.append(f'habillages plein écran : {couvert / total:.0%} de la durée (max 50 %). Garder le créateur face caméra entre les maquettes.')

for a in avis:
    print('AVIS   ', a)
for e in erreurs:
    print('ERREUR ', e)
print('OK : toutes les règles automatiques sont respectées.' if not erreurs else f'{len(erreurs)} règle(s) violée(s) : rendu interdit.')
sys.exit(1 if erreurs else 0)
