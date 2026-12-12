"""Vérification finale d'une vidéo rendue, en UNE commande (économise les tokens : ne refais pas ces contrôles à la main).
Usage : python publisher/videos/verif_livrable.py <projet.json> <video.mp4> [--sans-son]
Produit, à côté de la vidéo : VERIF_<nom>.md (sorties brutes) + planche_<nom>.jpg (24 images, à REGARDER une fois).
Code de sortie 1 si un contrôle échoue. Le RAPPORT de l'agent cite ce fichier, il ne le réécrit pas.
  --sans-son : saute verif_son.py (si la découpe n'a pas changé depuis la dernière vérification)."""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image

ICI = Path(__file__).resolve().parent
projet, video = Path(sys.argv[1]), Path(sys.argv[2])
nom = video.stem
lignes, echecs = [f'# Vérification automatique : {video.name}', ''], []


def lance(titre, cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    lignes.extend([f'## {titre}', '```text', (r.stdout + r.stderr).strip()[-3000:], '```', ''])
    return r


env_py = [sys.executable, '-X', 'utf8']
if lance('controle_regles.py', env_py + [str(ICI / 'controle_regles.py'), str(projet)]).returncode:
    echecs.append('controle_regles.py')
if '--sans-son' not in sys.argv:
    vs = lance('verif_son.py', env_py + [str(ICI / 'verif_son.py'), str(projet), str(video)])
    if vs.returncode:
        echecs.append('verif_son.py')
    perte = next((l for l in vs.stdout.splitlines() if l.startswith('MOTS PERDUS :') and not l.endswith(': 0')), None)
    if perte:
        echecs.append(perte + ' (seuil de silence trop haut ? essayer "seuil_db": "auto")')

# flux image et son
pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                                'stream=codec_type,width,height,r_frame_rate,sample_rate,duration', '-of', 'json',
                                str(video)], capture_output=True, text=True).stdout)['streams']
v = next(s for s in pr if s['codec_type'] == 'video')
a = next((s for s in pr if s['codec_type'] == 'audio'), None)
lignes += ['## ffprobe', '```text', json.dumps(pr, indent=1), '```', '']
attendu = (1920, 1080) if json.loads(projet.read_text(encoding='utf-8')).get('format') == '16:9' else (1080, 1920)
if (v['width'], v['height']) != attendu:
    echecs.append(f'format {v["width"]}x{v["height"]} (attendu {attendu[0]}x{attendu[1]})')
if not a:
    echecs.append('pas de piste son')
else:
    if a.get('sample_rate') != '48000':
        echecs.append(f'son en {a.get("sample_rate")} Hz (attendu 48000)')
    if abs(float(a['duration']) - float(v['duration'])) > 0.1:
        echecs.append(f'image {v["duration"]} s / son {a["duration"]} s : décalage')

# planche de 24 images + part des images où Roger est visible
dur = float(v['duration'])
planche = video.with_name(f'planche_{nom}.jpg')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(video), '-vf', f'fps=24/{dur},scale=270:-1,tile=8x3',
                '-frames:v', '1', str(planche)], check=True)
im = Image.open(planche).convert('L')
w, h = im.width // 8, im.height // 3
habille = 0
for i in range(24):
    case = im.crop(((i % 8) * w, (i // 8) * h, (i % 8 + 1) * w, (i // 8 + 1) * h))
    hi = case.histogram()
    unis = (sum(hi[236:]) + sum(hi[:20])) / sum(hi)  # fond blanc ou noir uni = habillage plein écran
    habille += unis > 0.6
lignes += ['## Planche', f'{planche.name} : Roger visible sur environ {24 - habille}/24 images '
           f'(habillages plein écran : {habille}/24).', '']
if habille > 12:
    echecs.append(f'habillages sur {habille}/24 images : Roger doit être visible au moins la moitié du temps')

# planche des évènements : une image au milieu de chacun (les visuels brefs échappent à la planche régulière)
evj = Path(cfg_travail := json.loads(projet.read_text(encoding='utf-8'))['travail']) / 'evenements.json'
if evj.exists():
    evs = [e for e in json.loads(evj.read_text(encoding='utf-8')) if e['type'] not in ('fin', 'visage')]
    ims = []
    for k, e in enumerate(evs):
        f = video.with_name(f'_ev{k}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{(e['t0'] + e['t1']) / 2:.2f}", '-i', str(video),
                        '-frames:v', '1', '-vf', 'scale=216:-1', str(f)], check=True)
        ims.append(Image.open(f).convert('RGB'))
        f.unlink()
    if ims:
        col = 8
        pe = Image.new('RGB', (216 * col, ims[0].height * ((len(ims) + col - 1) // col)), 'white')
        for k, im in enumerate(ims):
            pe.paste(im, ((k % col) * 216, (k // col) * im.height))
        pe.save(video.with_name(f'planche_evenements_{nom}.jpg'))
        lignes += ['## Planche des évènements', f'planche_evenements_{nom}.jpg : {len(ims)} évènements, dans l’ordre : '
                   + ', '.join(f"{e['type']} {e['nom']} ({e['t0']:.1f} s)" for e in evs), '']

lignes += ['## Verdict', 'ÉCHEC : ' + ' ; '.join(echecs) if echecs else 'OK : tous les contrôles automatiques passent. '
           'Reste à regarder la planche (sous-titres lisibles, rien de coupé, captures et objets visibles).']
sortie = video.with_name(f'VERIF_{nom}.md')
sortie.write_text('\n'.join(lignes), encoding='utf-8')
print(lignes[-1])
print(sortie)
print(planche)
sys.exit(1 if echecs else 0)
