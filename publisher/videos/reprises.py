"""Détecte les reprises de téléprompteur et les mots en trop (à lancer après phrases.py ; le projet contient "script").

  python publisher/videos/reprises.py <projet.json>            liste des zones suspectes
  python publisher/videos/reprises.py <projet.json> 84.0-88.6  LOUPE : mots isolés + énergie du son (50 ms) de la zone
                                                    (ajouter --en pour un passage en anglais)
  python publisher/videos/reprises.py <projet.json> --sous-titres  sous-titres comparés au script (après les coupes)
  python publisher/videos/reprises.py <projet.json> --retranscrire 270-305  refait les mots d'une zone phrase par phrase

Indices utilisés (Whisper « lisse » les répétitions quand il transcrit le rush entier) :
  1. texte des phrases (phrases.json) : groupe de mots répété (« on n'attend pas de toi, on n'attend pas de toi »,
     « … une information. » puis « Une information que … ») ;
  2. comparaison au script lu : mots en trop (« Je reprends », « est-ce que ça va arrêter ») ;
  3. mots anormalement longs dans transcript.json (> 0,8 s) : une reprise cachée dedans (« une » de 1,6 s).
Méthode pour CHAQUE zone : loupe -> repérer la 1re prise et le silence (énergie < -45 dB) juste avant la bonne
prise -> "supprimer": [début de la 1re prise - 0,1, fin du silence - 0,03] (on garde la DERNIÈRE prise, on ne coupe
jamais dans un mot) -> verif_son.py, puis relire le passage : aucun mot en double, aucun mot amputé."""
import difflib
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
work = Path(cfg['travail'])
src = cfg['face']['source']


def nm(x):
    x = unicodedata.normalize('NFD', x.lower().replace('’', "'"))
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in x if unicodedata.category(c) != 'Mn'))


def toks(texte):
    return [nm(t) for t in re.split(r"[\s'’-]+", texte) if nm(t)]


if '--retranscrire' in sys.argv:  # refait les mots d'une zone phrase par phrase (Whisper déraille sur un long rush)
    import shutil
    import stt
    a, b = map(float, sys.argv[sys.argv.index('--retranscrire') + 1].split('-'))
    tr = work / 'transcript.json'
    shutil.copy(tr, work / 'transcript.avant_retranscription.json')
    d = json.loads(tr.read_text(encoding='utf-8'))
    nouveaux = []
    for p in json.loads((work / 'phrases.json').read_text(encoding='utf-8')):
        if p['a'] < a or p['de'] > b:
            continue
        f = work / '_phrase.wav'
        x0, x1 = max(0, p['de'] - 0.12), p['a'] + 0.12
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{x0:.3f}', '-t', f'{x1 - x0:.3f}', '-i', src, '-ac', '1',
                        '-ar', '16000', str(f)], check=True)
        r = stt.transcrire(str(f), '', True)
        ws = r[0] if isinstance(r, tuple) else r.get('words', r)
        nouveaux += [dict(word=w['word'], start=round(w['start'] + x0, 3), end=round(w['end'] + x0, 3)) for w in ws]
        print(f"{p['de']:7.2f}  " + ' '.join(w['word'].strip() for w in ws))
    d['words'] = sorted([w for w in d['words'] if not a <= w['start'] <= b] + nouveaux, key=lambda w: w['start'])
    tr.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    print(f'{len(nouveaux)} mots refaits entre {a} et {b} s (sauvegarde : transcript.avant_retranscription.json)')
    sys.exit()

if '--sous-titres' in sys.argv:  # sous-titres (mots gardés après les coupes) comparés au script
    W = json.loads((work / 'transcript.json').read_text(encoding='utf-8'))['words']
    sup = cfg['face'].get('supprimer', [])
    W = [w for w in W if not any(s0 <= (w['start'] + w['end']) / 2 < s1 for s0, s1 in sup)]
    sc = [t for t in re.split(r"[\s'’-]+", cfg.get('script', '')) if nm(t)]
    sm = difflib.SequenceMatcher(None, [nm(w['word']) for w in W], [nm(t) for t in sc], autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal':
            t = W[min(i1, len(W) - 1)]['start']
            print(f"{t:7.2f} {op:8s} sous-titre « {' '.join(w['word'].strip() for w in W[i1:i2])} »  script « {' '.join(sc[j1:j2])} »")
    print('Mot manquant (insert) = mot daté dans une zone coupée : recaler son temps dans work/transcript.json sur la '
          'bonne prise (loupe). Faute : "corrections" du projet ("mot@temps": "remplacement"). Texte inventé par '
          'Whisper (« Sous-titrage … ») : le retirer de work/transcript.json.')
    sys.exit()

if len(sys.argv) > 2:  # loupe
    import stt
    a, b = map(float, sys.argv[2].split('-'))
    f = work / '_loupe.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', src, '-ac', '1',
                    '-ar', '16000', str(f)], check=True)
    if '--en' in sys.argv:  # passage en anglais : la transcription française le « traduit »
        segs, _ = stt._model().transcribe(stt._audio(str(f)), language='en', word_timestamps=True, beam_size=5,
                                          temperature=0, vad_filter=False)
        ws = [dict(word=w.word, start=w.start, end=w.end) for sg in segs for w in sg.words]
    else:
        r = stt.transcrire(str(f), '', True)
        ws = r[0] if isinstance(r, tuple) else r.get('words', r)
    print('MOTS  ', ' '.join(f"{w['word'].strip()}[{w['start'] + a:.2f}]" for w in ws))
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 's16le', '-'],
                                     capture_output=True).stdout, np.int16).astype(float)
    db = [20 * np.log10(np.sqrt(np.mean(x[i:i + 800] ** 2)) / 32768 + 1e-9) for i in range(0, len(x) - 800, 800)]
    print('ÉNERGIE', ' '.join(f'{a + i * .05:.2f}:{d:.0f}' for i, d in enumerate(db)))
    print('(< -45 dB = silence ; couper dans un silence, garder la dernière prise)')
    sys.exit()

phrases = json.loads((work / 'phrases.json').read_text(encoding='utf-8'))
zones = []

# 1. répétitions dans le texte des phrases (et à la jonction de deux phrases)
seq = []  # (mot, indice de phrase)
for i, p in enumerate(phrases):
    seq += [(t, i) for t in toks(p['texte'])]
k_vus = set()
for k in range(8, 1, -1):
    for i in range(len(seq) - 2 * k + 1):
        if [s[0] for s in seq[i:i + k]] == [s[0] for s in seq[i + k:i + 2 * k]] and i not in k_vus:
            p0, p1 = phrases[seq[i][1]], phrases[seq[i + 2 * k - 1][1]]
            zones.append((p0['de'], p1['a'], 'répétition', ' '.join(s[0] for s in seq[i:i + k])))
            k_vus.update(range(i, i + 2 * k))

# 2. mots hors script
script = cfg.get('script', '')
if script:
    st = toks(script)
    sm = difflib.SequenceMatcher(None, [s[0] for s in seq], st, autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op in ('equal', 'insert') or (op == 'replace' and a2 - a1 <= b2 - b1 + 1):
            continue  # mots simplement mal transcrits (« la ravel » pour Laravel) : pas une reprise
        p0, p1 = phrases[seq[a1][1]], phrases[seq[a2 - 1][1]]
        zones.append((p0['de'], p1['a'], 'hors script', ' '.join(s[0] for s in seq[a1:a2])))
else:
    print('AVIS : ajoute "script" (texte lu au téléprompteur) au projet pour comparer.')

# 3. mots étirés (reprise avalée par Whisper)
tr = work / 'transcript.json'
if tr.exists():
    W = json.loads(tr.read_text(encoding='utf-8'))['words']
    for j, w in enumerate(W[:-1]):
        if w['end'] - w['start'] > 0.8 and W[j + 1]['start'] - w['end'] < 0.15:
            zones.append((w['start'] - 1.0, W[j + 1]['end'] + 0.5, 'mot étiré', f"« {w['word'].strip()} » {w['end'] - w['start']:.1f} s"))

# 4. faux départs : DANS un même mot (ou entre deux mots collés), parole, silence >= 0,2 s, parole.
#    Whisper écrit le mot une fois et l'étire : « intégrer les diffé-… différents », « un vé-… un véritable ».
if tr.exists() and cfg.get('face', {}).get('source'):
    import numpy as np
    src = cfg['face']['source']
    pcm = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'],
                         capture_output=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    hop = 800  # 50 ms
    db = 20 * np.log10(np.sqrt(np.array([np.mean(x[i:i + hop] ** 2) for i in range(0, len(x) - hop, hop)])) + 1e-9)
    parle = db > -45
    for j, w in enumerate(W[:-1]):
        a0, a1 = w['start'], w['end']
        if a1 - a0 < 0.6:  # seul un mot étiré peut cacher un faux départ
            continue
        seg = parle[int(a0 / .05):int(a1 / .05) + 1]
        # cherche parole -> trou >= 4 cases (0,2 s) -> parole, à l'intérieur de la portée du mot
        k, n_trou, vu_parole = 0, 0, False
        for v in seg:
            if v:
                if vu_parole and n_trou >= 4:
                    zones.append((a0 - 1.0, a1 + 1.0, 'faux départ', f"« {w['word'].strip()} » : silence de {n_trou * .05:.2f} s dans le mot"))
                    break
                vu_parole, n_trou = True, 0
            elif vu_parole:
                n_trou += 1
plages = [p['face'] for p in cfg.get('parties', []) if isinstance(p.get('face'), list)]
if plages:  # prise à plusieurs vidéos : seulement les alertes de la plage de CE projet
    zones = [z for z in zones if any(z[0] < b and a < z[1] for a, b in plages)]
deja = [tuple(s) for s in cfg.get('face', {}).get('supprimer', [])]
for de, a, typ, txt in sorted(zones):
    couvert = any(s0 < a and de < s1 for s0, s1 in deja)
    print(f'{de:7.2f}-{a:7.2f}  {typ:12s} {txt}{"   (déjà dans supprimer)" if couvert else ""}')
print(f'{len(zones)} zone(s) à examiner à la loupe : reprises.py {sys.argv[1]} <de>-<a>')
