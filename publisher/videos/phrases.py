"""Découpe la voix d'un rush en phrases sur les vrais silences, et transcrit chaque phrase séparément.
Sert à repérer les reprises de téléprompteur (Whisper les fusionne quand il transcrit tout le rush d'un coup).

Usage : python publisher/videos/phrases.py <projet.json> [seuil_db=-50] [pause_min=0.2]
Écrit dans le dossier de travail :
  silences.json : silences mesurés en RMS (fenêtres de 20 ms), utilisé ensuite par le montage ;
  phrases.json  : [{de, a, texte}] ; affiche la liste pour choisir les plages `supprimer`."""
import json
import sys
import wave
from pathlib import Path

import httpx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
face = cfg.get('face', cfg)
work = Path(cfg['travail'])
arg_seuil = sys.argv[2] if len(sys.argv) > 2 else str(face.get('seuil_db', 'auto'))
pmin = float(sys.argv[3]) if len(sys.argv) > 3 else 0.2
w = wave.open(str(work / 'voix.wav'))
sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).mean(1) / 32768
hop = int(0.02 * sr)
db = np.array([20 * np.log10(np.sqrt((a[i:i + hop] ** 2).mean()) + 1e-9) for i in range(0, len(a) - hop, hop)])
if arg_seuil == 'auto':
    # seuil adapté au rush : bruit de fond réel + 14 dB. Un seuil fixe (-50) coupait les fins de mots
    # d'un rush enregistré bas (voix à -34 dB, pièce à -78 dB).
    thr = float(min(-45.0, max(-70.0, np.percentile(db, 10) + 14)))
    print(f'seuil automatique : {thr:.1f} dB (bruit de fond {np.percentile(db, 10):.1f} dB)', flush=True)
else:
    thr = float(arg_seuil)
sil, st = [], None
for i, q in enumerate(db < thr):
    if q and st is None:
        st = i
    if not q and st is not None:
        if (i - st) * 0.02 >= pmin:
            sil.append((round(st * 0.02, 3), round(i * 0.02, 3)))
        st = None
if st is not None:
    sil.append((round(st * 0.02, 3), round(len(db) * 0.02, 3)))
(work / 'silences.json').write_text(json.dumps(sil))
if '--silences-seulement' in sys.argv:
    print(f'{len(sil)} silences')
    sys.exit()
# phrases = zones parlées séparées par une pause de plus de 0,45 s
speech, cur = [], 0.0
for s, e in sil:
    if s > cur:
        speech.append([cur, s])
    cur = e
if cur < len(a) / sr:
    speech.append([cur, len(a) / sr])
phr = []
for s, e in speech:
    if phr and s - phr[-1][1] < 0.45:
        phr[-1][1] = e
    elif e - s > 0.12:
        phr.append([s, e])
import stt as _stt
key = _stt.cle_groq()  # sans clé : transcription locale
cache = work / 'phrases.json'
old = {f"{p['de']}-{p['a']}": p['texte'] for p in json.loads(cache.read_text(encoding='utf-8'))} if cache.exists() else {}
out = []
for s, e in phr:
    k = f'{round(s, 2)}-{round(e, 2)}'
    if not old.get(k):
        seg = a[int(max(0, s - 0.05) * sr):int((e + 0.05) * sr)]
        buf = work / '_p.wav'
        with wave.open(str(buf), 'wb') as o:
            o.setnchannels(1)
            o.setsampwidth(2)
            o.setframerate(sr)
            o.writeframes((seg * 32767).astype(np.int16).tobytes())
        if cfg.get('transcription') == 'local' or not key:
            import stt
            old[k] = stt.transcrire(buf, 'Euh, hmm, je... je reprends. ' + face.get('vocabulaire', ''), mots=False)['text']
        else:
            import time
            for essai in range(8):  # limite de débit Groq : on attend et on réessaie
                r = httpx.post('https://api.groq.com/openai/v1/audio/transcriptions', headers={'Authorization': 'Bearer ' + key},
                               files={'file': ('p.wav', buf.read_bytes(), 'audio/wav')},
                               data={'model': 'whisper-large-v3', 'language': 'fr', 'temperature': '0',
                                     'prompt': 'Euh, hmm, je... je reprends. ' + face.get('vocabulaire', '')}, timeout=120)
                if r.status_code == 200:
                    break
                time.sleep(min(30, float(r.headers.get('retry-after', 3 * (essai + 1)))))
            old[k] = r.json().get('text', '').strip() if r.status_code == 200 else ''
    out.append(dict(de=round(s, 2), a=round(e, 2), texte=old[k]))
cache.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding='utf-8')
for i, p in enumerate(out):
    print(f"{i:3d} {p['de']:7.2f}-{p['a']:7.2f}  {p['texte']}")
