"""Aperçu du calque 16:9 sans rendu : chaque scène posée sur une image du rush, une capture par scène.

Usage : python publisher/videos/test_calque_169.py <image_fond_1920x1080.jpg> <dossier_sortie>
Produit test_<scene>.jpg et une planche planche_scenes.jpg (à regarder une fois)."""
import json
import sys
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import face_edit as fe  # noqa: E402

fond, sortie = Path(sys.argv[1]), Path(sys.argv[2])
sortie.mkdir(parents=True, exist_ok=True)
ic = lambda n: (ICI / 'assets' / 'icones3d' / f'{n}.png').resolve().as_uri()  # noqa: E731
em = lambda c: json.loads((ICI / 'assets' / 'emojis' / f'{c}.json').read_text(encoding='utf-8'))  # noqa: E731
E = [
    dict(type='maquette', scene='liste', t0=0, t1=5, tag='Après la démo', titre='Ce que personne <em>ne vous dit</em>',
         items=[dict(t='La sécurité', s='du code qui marche, pas forcément sûr'), dict(t='La mise en ligne', s='hébergement, domaine, sauvegardes'),
                dict(t='La suite', s='bugs, mises à jour, demandes')], pill='Faites relire le code'),
    dict(type='maquette', scene='liste_points', t0=10, t1=15, tag='La checklist', titre='Les <em>10 points</em>', final=True,
         items=[f'Point numéro {k}' for k in range(1, 11)], pill="Fais une capture d'écran"),
    dict(type='maquette', scene='compteur', t0=20, t1=25, tag='Vitesse', titre='Livré en <em>deux jours</em>', valeur=2, suffixe=' jours', legende='grâce à l’IA'),
    dict(type='maquette', scene='compteur', t0=30, t1=35, tag='Progression', titre='Un <em>anneau</em>', valeur=80, suffixe=' %', anneau=True, max=100, legende='légende sous le compteur'),
    dict(type='maquette', scene='verre', t0=40, t1=45, tag='Avant la mise en ligne', titre='Ce qu’il faut <em>vérifier</em>',
         items=['La sécurité', 'Les sauvegardes', 'Le nom de domaine', 'La maintenance'], reperes=[40.5, 41, 41.5, 42]),
    dict(type='maquette', scene='interdit', t0=50, t1=55, tag='À éviter', titre='Trop de <em>tirets</em>', src3d=ic('prohibited'), reperes=[51.5]),
    dict(type='maquette', scene='objets', t0=60, t1=65, tag='Le métier', titre='Ce qui reste <em>utile</em>',
         items=[dict(src=ic('laptop'), t='Construire'), dict(src=ic('shield'), t='Vérifier'), dict(src=ic('light_bulb'), t='Décider')]),
    dict(type='maquette', scene='barres', t0=70, t1=75, tag='Comparaison', titre='Des <em>barres</em>', items=[dict(t='Avant', v=10), dict(t='Après', v=2)], unite=' j'),
    dict(type='maquette', scene='courbe', t0=80, t1=85, tag='Évolution', titre='Une <em>courbe</em>', points=[1, 2, 2, 4, 7], fin='x7', legende='exemple'),
    dict(type='kinetic', t0=90, t1=95, mots=[dict(w='Personne', t=90.2), dict(w='ne', t=90.5), dict(w='vous', t=90.7), dict(w='explique', t=91.0)]),
    dict(type='derriere', t0=100, t1=105, texte='MÉTIER', tete=230),
    dict(type='emoji', t0=110, t1=115, src=(ICI / 'assets' / 'emojis' / '1f3e0.png').resolve().as_uri(), lottie_data=em('1f3e0')),
    dict(type='cta', t0=120, t1=125, texte='Le lien est en bio'),
    dict(type='fin', t0=130, t1=135, mots=['Montée', 'par', 'Motivy'], acc=2, signature='Ton nom'),
]
caps2 = [dict(ws=[dict(w='Tout le monde vous dit', t=110.0)], acc=-1, t0=110, end=111, cote='gauche'),
         dict(ws=[dict(w='qu’avec l’IA vous pouvez', t=111.0)], acc=-1, t0=111, end=112, cote='droite'),
         dict(ws=[dict(w='créer une application', t=0.6)], acc=-1, t0=0.5, end=4.5, cote='gauche'),
         dict(ws=[dict(w='sans être développeur', t=120.5)], acc=-1, t0=120.5, end=124, cote='droite')]
moments = {'liste': 4, 'liste_points': 14, 'compteur': 24, 'anneau': 34, 'verre': 44, 'interdit': 54, 'objets': 64, 'barres': 74,
           'courbe': 84, 'kinetic': 91.5, 'derriere': 102, 'emoji_gauche': 110.5, 'emoji_droite': 111.5, 'cta': 122, 'fin': 133}
data = dict(events=E, caps=[], caps2=caps2, brand='#872323', accent='#f3a48e', fond='#ffffff', sombre='#0a0a0a',
            halo='rgba(135,35,35,.10)', style='cote', cou_y=None, W=1920, H=1080, face=[960, 430], ecart=250)
page = (ICI / 'parole_overlay_169.html').read_text(encoding='utf-8')
html = sortie / 'test_overlay.html'
html.write_text(page.replace('__FONTS__', fe.FONTS).replace('__LOTTIE__', (ICI / 'assets' / 'lottie.min.js').resolve().as_uri())
                .replace('__DATA__', json.dumps(data, ensure_ascii=False)), encoding='utf-8')
bg = Image.open(fond).convert('RGBA').resize((1920, 1080))
vignettes = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.goto(html.resolve().as_uri())
    pg.wait_for_timeout(1500)
    for nom, t in moments.items():
        pg.evaluate(f'seek({t})')
        ov = Image.open(BytesIO(pg.screenshot(omit_background=True))).convert('RGBA')
        im = Image.alpha_composite(bg, ov).convert('RGB')
        im.save(sortie / f'test_{nom}.jpg', quality=85)
        vignettes.append(im.resize((640, 360)))
    b.close()
pl = Image.new('RGB', (640 * 4, 360 * ((len(vignettes) + 3) // 4)), 'black')
for i, v in enumerate(vignettes):
    pl.paste(v, ((i % 4) * 640, (i // 4) * 360))
pl.save(sortie / 'planche_scenes.jpg', quality=85)
print('ok', sortie / 'planche_scenes.jpg')
