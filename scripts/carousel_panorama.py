"""Carrousel panoramique continu (style « portfolio » sombre) : une fresque de N x 1080 x 1350 rendue en une fois,
puis découpée en slides PNG et assemblée en PDF.

Usage : python scripts/carousel_panorama.py <spec.json> <dossier_sortie> <prefixe>
La spec décrit les slides (onglet de navigation, titre, carte HTML, photo détourée). Les photos détourées
sont des PNG transparents ; chemins relatifs au fichier de spec.
"""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / 'python' / 'fonts'
SW, SH = 1080, 1350
THEMES = {
    'vert': dict(g1='#0b3b34', g2='#08302b', g3='#0a3a33', base='#021110', acc='#5eead4', card='rgba(8, 22, 20, 0.95)'),
    'nuit': dict(g1='#13265a', g2='#0d1d47', g3='#16306b', base='#050b1c', acc='#7cc4ff', card='rgba(8, 15, 36, 0.95)'),
    'anthracite': dict(g1='#2a2a2e', g2='#1f1f23', g3='#302620', base='#0c0c0e', acc='#ff8a3d', card='rgba(18, 18, 21, 0.95)'),
    'brun': dict(g1='#3d2614', g2='#2e1c0f', g3='#45301a', base='#140b05', acc='#ffc266', card='rgba(26, 16, 9, 0.95)'),
    'bordeaux': dict(g1='#6e1c1c', g2='#4a1210', g3='#7a2222', base='#150d0c', acc='#f3a48e', card='rgba(26, 13, 12, 0.94)', hi='#f3a48e'),
    'ardoise': dict(g1='#24213f', g2='#1a1830', g3='#2b2550', base='#0a0914', acc='#b4a7ff', card='rgba(16, 14, 30, 0.95)'),
}

CSS = """
@font-face { font-family: Jakarta; src: url(fonts/PlusJakartaSans.ttf); font-weight: 200 800; }
@font-face { font-family: PoppinsBlack; src: url(fonts/Poppins-Black.ttf); }
@font-face { font-family: Mono; src: url(fonts/IBMPlexMono-Medium.ttf); }
* { margin: 0; padding: 0; box-sizing: border-box; }
body { width: WIDTHpx; height: 1350px; overflow: hidden; font-family: Jakarta, sans-serif; color: #f4f7f6;
  background: radial-gradient(1400px 900px at 10% 15%, var(--g1) 0%, transparent 70%),
              radial-gradient(1600px 1000px at 55% 90%, var(--g2) 0%, transparent 70%),
              radial-gradient(1400px 900px at 95% 20%, var(--g3) 0%, transparent 70%), var(--base); position: relative; }
.wave { position: absolute; inset: 0; width: WIDTHpx; height: 1350px; }
.wave path { fill: none; stroke: var(--hi, #facc15); stroke-width: 5; opacity: 0.85; }
.wave path.soft { stroke: var(--acc); stroke-width: 2; opacity: 0.25; }
.slide { position: absolute; top: 0; width: 1080px; height: 1350px; overflow: hidden; }
.nav { position: absolute; top: 56px; left: 70px; right: 70px; display: flex; justify-content: center; gap: 22px; white-space: nowrap;
  font-size: 19px; font-weight: 600; letter-spacing: 0.08em; color: rgba(244, 247, 246, 0.55); }
.nav span { padding: 8px 18px; border-radius: 999px; }
.nav span.on { background: var(--acc); color: var(--base); }
.kicker { display: inline-block; border: 2px solid var(--hi, #facc15); color: var(--hi, #facc15); border-radius: 999px; padding: 8px 22px;
  font-size: 24px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; }
.title { font-family: PoppinsBlack, sans-serif; font-size: 92px; line-height: 1.02; letter-spacing: -0.02em; margin-top: 26px;
  background: linear-gradient(180deg, #ffffff 30%, var(--acc) 100%); -webkit-background-clip: text; color: transparent; }
.title.md { font-size: 66px; }
.sub { font-size: 34px; line-height: 1.4; color: rgba(244, 247, 246, 0.82); margin-top: 26px; max-width: 600px; }
.head { position: absolute; left: 80px; right: 80px; top: 150px; }
.card { position: absolute; left: 100px; width: 640px; background: var(--card); border: 1px solid color-mix(in srgb, var(--acc) 25%, transparent);
  border-radius: 28px; box-shadow: 0 30px 60px rgba(0, 0, 0, 0.55); padding: 34px 36px; }
.card h4 { font-size: 22px; letter-spacing: 0.1em; text-transform: uppercase; color: var(--acc); margin-bottom: 18px; }
.card p { font-size: 30px; line-height: 1.42; color: rgba(244, 247, 246, 0.9); }
.card b { color: var(--hi, #facc15); }
.term { font-family: Mono, monospace; font-size: 24px; line-height: 1.55; color: #cfe9e4; background: #010b0a; border-radius: 16px; padding: 24px 26px; }
.term .bar { display: flex; gap: 9px; margin-bottom: 16px; } .term .bar i { width: 13px; height: 13px; border-radius: 50%; background: #2c3f3c; }
.term .bar i:first-child { background: var(--hi, #facc15); }
.term .k { color: var(--acc); } .term .y { color: var(--hi, #facc15); } .term .r { color: #f87171; } .term .g { color: #4ade80; } .term .d { color: #6b8580; }
.bubble { font-size: 28px; line-height: 1.4; padding: 20px 26px; border-radius: 22px; margin-bottom: 16px; max-width: 92%; }
.bubble.me { background: color-mix(in srgb, var(--acc) 22%, var(--base)); margin-left: auto; border-bottom-right-radius: 6px; }
.bubble.ai { background: rgba(255, 255, 255, 0.07); border-bottom-left-radius: 6px; }
.tag { display: inline-block; font-size: 22px; font-weight: 800; padding: 6px 16px; border-radius: 999px; background: #f87171; color: #1a0606; margin-top: 8px; }
.tag.ok { background: #4ade80; color: #04140b; }
.photo { z-index: 2; position: absolute; bottom: 0; height: 1000px;
  filter: drop-shadow(5px 0 0 var(--hi, #facc15)) drop-shadow(-5px 0 0 var(--hi, #facc15)) drop-shadow(0 5px 0 var(--hi, #facc15)) drop-shadow(0 -5px 0 var(--hi, #facc15))
          drop-shadow(0 30px 50px rgba(0, 0, 0, 0.6)); }
.dock { z-index: 5; position: absolute; left: 70px; right: 70px; bottom: 44px; display: flex; align-items: center; justify-content: space-between;
  background: color-mix(in srgb, var(--base) 88%, transparent); border: 1px solid color-mix(in srgb, var(--acc) 20%, transparent); border-radius: 999px; padding: 14px 18px 14px 30px; font-size: 24px; }
.dock .who { font-weight: 700; } .dock .who em { font-style: normal; color: rgba(244, 247, 246, 0.6); font-weight: 500; margin-left: 12px; }
.dock .cta { background: var(--hi, #facc15); color: var(--base); font-weight: 800; padding: 10px 26px; border-radius: 999px; }
.num { position: absolute; top: 140px; right: 80px; font-family: Mono, monospace; font-size: 22px; color: rgba(244, 247, 246, 0.5); }
"""


def build(spec_path, out_dir, prefix):
    from playwright.sync_api import sync_playwright

    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    if spec.get('design') == 'editorial':  # design éditorial : polices et couleurs du profil, objets qui traversent les slides
        import carousel_editorial
        return carousel_editorial.build(spec_path, out_dir, prefix)
    slides = spec['slides']
    n = len(slides)
    width = n * SW
    out_dir = Path(out_dir).resolve()
    work = out_dir / f'.{prefix}_build'
    shutil.rmtree(work, ignore_errors=True)
    (work / 'fonts').mkdir(parents=True)
    for f in ['PlusJakartaSans.ttf', 'Poppins-Black.ttf', 'IBMPlexMono-Medium.ttf']:
        shutil.copy(FONTS / f, work / 'fonts' / f)

    nav = spec['nav']
    html = []
    for i, s in enumerate(slides):
        x = i * SW
        tabs = ''.join(f'<span class="{"on" if t == s["tab"] else ""}">{t}</span>' for t in nav)
        photo = ''
        if s.get('photo'):
            src = (spec_path.parent / s['photo']).resolve()
            name = f'p{i}.png'
            shutil.copy(src, work / name)
            px = s.get('photo_x', 560)
            ph = s.get('photo_h', 1000)
            photo = f'<img class="photo" src="{name}" style="left:{px}px;height:{ph}px">'
        html.append(f'''
<div class="slide" style="left:{x}px">
  <div class="nav">{tabs}</div>
  <div class="num">{"" if n == 1 else f"{i + 1:02d} / {n:02d}"}</div>
  <div class="head">{s.get('head', '')}</div>
  {s.get('body', '')}
  {photo}
  <div class="dock"><span class="who">{spec.get('nom', '')}<em>{spec.get('handle', '')}</em></span><span class="cta">{s.get('cta', 'Glisse')}</span></div>
</div>''')
    # Ligne continue qui traverse toutes les slides : elle invite à glisser
    pts = ' '.join(f'C {i * SW + 360} {1180 - (i % 2) * 260}, {i * SW + 720} {900 + (i % 2) * 260}, {(i + 1) * SW} {1040}' for i in range(n))
    wave = f'''<svg class="wave" viewBox="0 0 {width} 1350"><path d="M 0 1040 {pts}"/>
      <path class="soft" d="M 0 300 {' '.join(f'S {i * SW + 700} {200 + (i % 2) * 180}, {(i + 1) * SW} 300' for i in range(n))}"/></svg>'''
    theme = ':root {' + ''.join(f' --{k}: {v};' for k, v in THEMES[spec.get('theme', 'vert')].items()) + ' }'
    doc = f'<!doctype html><html><head><meta charset="utf-8"><style>{theme}{CSS.replace("WIDTH", str(width))}</style></head><body>{wave}{"".join(html)}</body></html>'
    (work / 'index.html').write_text(doc, encoding='utf-8')

    pano = work / 'pano.png'
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': width, 'height': SH})
        pg.goto((work / 'index.html').as_uri())
        pg.wait_for_timeout(600)
        pg.screenshot(path=str(pano))
        b.close()
    img = Image.open(pano).convert('RGB')
    files = []
    for i in range(n):
        f = out_dir / f'{prefix}_slide_{i + 1}.png'
        img.crop((i * SW, 0, (i + 1) * SW, SH)).save(f)
        files.append(f)
    pdf = out_dir / f'{prefix}.pdf'
    pages = [Image.open(f).convert('RGB') for f in files]
    pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=150)
    img.resize((width // 4, SH // 4)).save(out_dir / f'{prefix}_apercu.jpg', quality=88)
    shutil.rmtree(work, ignore_errors=True)
    print('\n'.join(str(f) for f in files + [pdf]), file=sys.stderr)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build(*sys.argv[1:4])
