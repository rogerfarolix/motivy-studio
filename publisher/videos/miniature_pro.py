"""Miniature « motion design » 9:16 : Roger détouré, halo, tuiles d'icônes en verre, grand titre avec mot surligné.
Usage : python publisher/videos/miniature_pro.py <config.json>
Sortie : <sortie>.png (1080x1920) + <sortie>_4x5.png (1080x1350). Regarder le résultat avant de livrer.

Config (JSON) :
  "video": rush, "temps": 12.4, "miroir": false     (ou "image": une photo)  : image de Roger (yeux ouverts, bouche
                                                      fermée ou expression nette : extraire 5 candidates d'abord)
  "personne": {"largeur": 1250, "x": 540, "y": 230} : taille et place du détourage (x = centre, y = haut)
  "fond": "#0b0b0b", "halo": "#ffffff"              : fond et lueur ; en COULEUR pour les miniatures (Roger : « pas toujours noir et blanc »),
                                                      ex. fond "#05070f" + halo "#2f6bff" (bleu), fond "#140404" + halo "#e0262b" (rouge)
  "decor": true                                      : le vrai décor flouté et assombri derrière (style 2)
  "accent": "#ffffff"                                : couleur du mot surligné (blanc = bloc blanc, texte noir)
  "haut": "Pour commencer sur les réseaux"           : petite ligne en haut (facultatif)
  "pastille": "SANS MATÉRIEL"                        : étiquette au-dessus du titre (facultatif)
  "surtitre": "Tu n'as pas de matériel ?"            : 1re ligne du titre
  "titre": "COMMENCE QUAND MÊME", "mot": "QUAND MÊME" : grande ligne ; "mot" = partie surlignée
  "souligne": true                                   : trait dessiné sous le titre
  "fantome": "PRODUIRE"                              : grand mot flou en bas (facultatif)
  "tuiles": [{"icone": "camera", "x": 170, "y": 520, "t": 190, "flou": 0, "derriere": false, "couleur": "#4f8cff"},
             {"logo": "visualstudiocode", ...}]      : icônes Lucide (libres, "couleur" au choix) ou logos Simple Icons
                                                      (CC0) affichés dans leur vraie couleur de marque
  "sortie": "publisher/publications_ready/<projet>/miniature"
Règles : rien en oblique (tuiles droites), aucun emoji, textes = mots de la vidéo, 3 à 5 tuiles, aucun texte
sur le visage (titre sous le menton). Tout l'important entre y 285 et 1635 (recadrage 4:5 d'Instagram)."""
import json
import subprocess
import sys
import urllib.request
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright
from profil import asset

ICI = Path(__file__).resolve().parent
cfg = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
sortie = Path(cfg['sortie'])
sortie.parent.mkdir(parents=True, exist_ok=True)
tmp = sortie.parent / '_mini'
tmp.mkdir(exist_ok=True)

# 1. image de Roger
if cfg.get('image'):
    im = Image.open(cfg['image']).convert('RGB')
else:
    f = tmp / 'frame.png'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(cfg['temps']), '-i', cfg['video'], '-frames:v', '1',
                    *(['-vf', 'hflip'] if cfg.get('miroir') else []), str(f)], check=True)
    im = Image.open(f).convert('RGB')

# 2. détourage (modèle « personne »)
from rembg import new_session, remove

pt = (1080, round(1080 * im.height / im.width))
m = remove(im.resize(pt), session=new_session('u2net_human_seg'), only_mask=True).resize(im.size, Image.BILINEAR)
cut = im.copy()
cut.putalpha(m)
cut = cut.crop(m.point(lambda a: 255 if a > 30 else 0).getbbox())
cut.save(tmp / 'personne.png')
im.resize((540, round(540 * im.height / im.width))).filter(ImageFilter.GaussianBlur(14)).save(tmp / 'decor.jpg')


def icone(t):
    if 'icone' in t:
        f = asset('icones', f'{t["icone"]}.svg')
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(urllib.request.urlopen(f'https://unpkg.com/lucide-static@0.460.0/icons/{t["icone"]}.svg').read())
        return f.read_text(encoding='utf-8')
    f = asset('logos', f'{t["logo"]}_couleur.svg')
    if not f.exists():  # logo dans sa VRAIE couleur de marque (Simple Icons, CC0)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(urllib.request.urlopen(urllib.request.Request(f'https://cdn.simpleicons.org/{t["logo"]}',
                                                                    headers={'User-Agent': 'Mozilla/5.0'})).read())
    return f.read_text(encoding='utf-8')


P = {'largeur': 1150, 'x': 540, 'y': 300, **cfg.get('personne', {})}
fond, halo, accent = cfg.get('fond', '#0b0b0b'), cfg.get('halo', '#ffffff'), cfg.get('accent', '#ffffff')
mot, titre = cfg.get('mot', ''), cfg.get('titre', '')
if mot and mot in titre:
    bloc = (f'<span class="blk">{mot}</span>' if accent.lower() in ('#fff', '#ffffff')
            else f'<span style="color:{accent}">{mot}</span>')
    titre = titre.replace(mot, bloc)
tuiles = cfg.get('tuiles', [])


def tuile(t):
    s = t.get('t', 190)
    return (f'<div class="tl" style="left:{t["x"] - s / 2}px;top:{t["y"] - s / 2}px;width:{s}px;height:{s}px;'
            f'filter:blur({t.get("flou", 0)}px)"><div class="ic" style="color:{t.get("couleur", "#fff")}">{icone(t)}</div></div>')


u = lambda p: p.resolve().as_uri()
page = f"""<html><head><style>
@font-face{{font-family:G;src:url({u(ICI / 'assets' / 'fonts' / 'Inter.woff2')}) format('woff2');font-weight:100 900}}
body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:{fond};font-family:G;position:relative}}
.dec{{position:absolute;inset:0;background:url({u(tmp / 'decor.jpg')}) center/cover;filter:brightness(.35)}}
.halo{{position:absolute;left:-200px;right:-200px;top:{P['y'] - 150}px;height:1300px;
  background:radial-gradient(closest-side,{halo}55,{halo}18 55%,transparent)}}
.tl{{position:absolute;border-radius:26%;background:linear-gradient(160deg,rgba(255,255,255,.16),rgba(255,255,255,.04));
  border:2px solid rgba(255,255,255,.22);box-shadow:0 30px 60px rgba(0,0,0,.45),inset 0 1px 0 rgba(255,255,255,.3);
  display:flex;align-items:center;justify-content:center}}
.ic{{width:52%;height:52%;color:#fff}} .ic svg{{width:100%;height:100%;stroke-width:1.6}}
.p{{position:absolute;left:{P['x'] - P['largeur'] / 2}px;top:{P['y']}px;width:{P['largeur']}px;
  filter:drop-shadow(0 0 3px rgba(255,255,255,.55)) drop-shadow(0 0 40px {halo}40)}}
.bas{{position:absolute;left:0;right:0;bottom:0;height:900px;background:linear-gradient(transparent,{fond} 62%)}}
.fan{{position:absolute;left:-40px;right:-40px;bottom:30px;text-align:center;font:900 300px/1 G;letter-spacing:-.05em;
  color:rgba(255,255,255,.22);filter:blur(10px)}}
.haut{{position:absolute;left:0;right:0;top:150px;text-align:center;font:500 42px/1 G;color:rgba(255,255,255,.85);word-spacing:.5em}}
.tx{{position:absolute;left:50px;right:50px;top:1150px;text-align:center;color:#fff}}
.pas{{display:inline-block;background:#fff;color:#0b0b0b;font:800 46px/1 G;padding:18px 30px;border-radius:16px;margin-bottom:26px}}
.sur{{font:800 72px/1.1 G;letter-spacing:-.02em}}
.ti{{margin-top:14px;font:900 128px/1 G;letter-spacing:-.045em}}
.blk{{display:inline-block;margin-top:10px;background:#fff;color:#0b0b0b;padding:.02em .14em;border-radius:.12em;white-space:nowrap}}
svg.sl{{display:block;margin:22px auto 0}}
</style></head><body>
{'<div class="dec"></div>' if cfg.get('decor') else ''}<div class="halo"></div>
{''.join(tuile(t) for t in tuiles if t.get('derriere'))}
<img class="p" src="{u(tmp / 'personne.png')}">
<div class="bas"></div>
{f'<div class="fan" style="font-size:{min(300, 1650 // max(len(cfg["fantome"]), 1))}px">{cfg["fantome"]}</div>' if cfg.get('fantome') else ''}
{''.join(tuile(t) for t in tuiles if not t.get('derriere'))}
{f'<div class="haut">{cfg["haut"]}</div>' if cfg.get('haut') else ''}
<div class="tx">{f'<div class="pas">{cfg["pastille"]}</div>' if cfg.get('pastille') else ''}
<div class="sur">{cfg.get('surtitre', '')}</div><div class="ti">{titre}</div>
{'<svg class="sl" width="760" height="30" viewBox="0 0 760 30"><path d="M8 18 C 160 6, 330 26, 470 14 S 690 8, 752 16" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg>' if cfg.get('souligne', True) else ''}
</div></body></html>"""
h = tmp / 'mini.html'
h.write_text(page, encoding='utf-8')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    pg.goto(u(h))
    pg.wait_for_timeout(800)
    png = pg.screenshot()
    b.close()
img = Image.open(BytesIO(png)).convert('RGB')
img.save(sortie.with_suffix('.png'))
img.crop((0, 285, 1080, 1635)).save(sortie.parent / f'{sortie.name}_4x5.png')  # zone de la grille Instagram (4:5 centré)
print(sortie.with_suffix('.png'))
