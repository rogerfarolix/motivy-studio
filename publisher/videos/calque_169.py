"""Fabrique parole_overlay_169.html (YouTube 16:9, 1920x1080) à partir du calque vertical parole_overlay.html.

Usage : python publisher/videos/calque_169.py
Le calque vertical reste la référence : ses scènes et ses animations sont reprises telles quelles, seules la feuille
de style (calque_169.css) et les positions écrites en dur sont adaptées à l'écran large. À relancer après toute
modification du calque vertical, puis reposer le verrou : python publisher/videos/calque_169.py --verrou
"""
import hashlib
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
ZONE = re.compile(r'/\* ===== ZONE AGENT : DEBUT =====(.*?)/\* ===== ZONE AGENT : FIN ===== \*/', re.S)

R = [
    # position des lignes de la scène « liste » : une colonne jusqu'à 4, deux au-delà
    ("const UL=`", "const glpos=(i,k)=>{const n=Math.ceil(k/2);return k<=4?`left:400px;right:400px;top:${290+i*(k>3?140:170)}px`"
                   ":`left:${i<n?140:990}px;width:790px;top:${290+(i%n)*140}px`};\nconst UL=`"),
    # scènes dont les positions sont écrites dans le gabarit
    ('<div class="no" style="top:1000px">', '<div class="no" style="top:560px">'),
    ('<div class="no" style="top:1160px">', '<div class="no" style="top:700px">'),
    ('<div class="win" style="top:440px">', '<div class="win" style="top:290px">'),
    ('<div class="win" style="top:430px;height:640px">', '<div class="win" style="top:290px;height:540px">'),
    ('<div class="no" style="top:520px">', '<div class="no" style="top:300px">'),
    ('<div class="no" style="top:700px"><span>Les dégradés', '<div class="no" style="top:460px"><span>Les dégradés'),
    ('<div class="no" style="top:880px">', '<div class="no" style="top:620px">'),
    ('`<div class="chip4" style="top:${470+i*170}px">', '`<div class="chip4" style="top:${290+i*150}px">'),
    ('`<div class="chip4" style="top:${470+i*190}px">', '`<div class="chip4" style="top:${290+i*170}px">'),
    ('`<div class="chip4" style="top:${460+i*175}px">', '`<div class="chip4" style="top:${290+i*140}px">'),
    ('`<div class="chip4" style="top:${460+i*170}px">', '`<div class="chip4" style="top:${290+i*140}px">'),
    ('<div class="col" style="left:70px">', '<div class="col" style="left:300px">'),
    ('<div class="col" style="right:70px">', '<div class="col" style="right:300px">'),
    ('`<div class="gl" style="top:${430+i*(e.items.length>3?205:250)}px">', '`<div class="gl" style="${glpos(i,e.items.length)}">'),
    # objets : une rangée horizontale
    ("objets:e=>{const it=e.items||[],k=it.length,L=k<=1?[[140,800,640]]:k===2?[[60,450,460],[570,450,460]]:[[60,450,300],[570,450,300],[60,450,300],[570,450,300]];"
     "return `<div class=\"mq hide\"><div class=\"tag\">${e.tag||''}</div><div class=\"h\">${e.titre||''}</div>${it.map((o,i)=>{const[x,w,h]=L[i];const y=k<=2?470:(i<2?420:900);",
     "objets:e=>{const it=e.items||[],k=it.length,w=k<=1?720:k===2?620:k===3?480:390,hh=k<=1?400:k===2?360:k===3?300:250,x0=(1920-(k*w+(k-1)*40))/2;"
     "return `<div class=\"mq hide\"><div class=\"tag\">${e.tag||''}</div><div class=\"h\">${e.titre||''}</div>${it.map((o,i)=>{const x=x0+i*(w+40),h=hh,y=300;"),
    # compteur
    ('<div class="vg" style="top:470px;height:${r?900:640}px">', '<div class="vg" style="top:290px;height:${r?560:500}px">'),
    ('style="position:absolute;left:50%;top:60px;width:600px;height:600px;margin-left:-300px">',
     'style="position:absolute;left:50%;top:34px;width:380px;height:380px;margin-left:-190px">'),
    ('<div class="num" style="position:absolute;left:0;right:0;top:${60+300-75}px;text-align:center;font-size:150px"></div>',
     '<div class="num" style="position:absolute;left:0;right:0;top:${34+190-50}px;text-align:center;font-size:100px"></div>'),
    ('left:50px;right:50px;top:700px">', 'left:50px;right:50px;top:440px">'),
    ('<div class="num" style="position:absolute;left:0;right:0;top:170px;text-align:center;font-size:${e.taille||190}px"></div>',
     '<div class="num" style="position:absolute;left:0;right:0;top:110px;text-align:center;font-size:${e.taille||190}px"></div>'),
    ('left:50px;right:50px;top:430px">', 'left:50px;right:50px;top:360px">'),
    # barres
    ('<div class="vg" style="top:470px;height:880px"><div class="sh"></div><div class="bars">',
     '<div class="vg" style="top:290px;height:560px"><div class="sh"></div><div class="bars">'),
    ("(+x.v||0)/mx*440)", "(+x.v||0)/mx*280)"),
    # courbe
    ("mx=Math.max(...v),W=820,H=520,", "mx=Math.max(...v),W=1220,H=360,"),
    ('<div class="vg" style="top:470px;height:880px"><div class="sh"></div>\n   <svg viewBox="0 0 ${W} ${H}" style="position:absolute;left:50px;top:200px;',
     '<div class="vg" style="top:290px;height:560px"><div class="sh"></div>\n   <svg viewBox="0 0 ${W} ${H}" style="position:absolute;left:50px;top:110px;'),
    ('<div class="num cv" style="position:absolute;right:60px;top:70px;font-size:96px;opacity:0">',
     '<div class="num cv" style="position:absolute;right:60px;top:30px;font-size:80px;opacity:0">'),
    ('left:50px;right:50px;top:770px">', 'left:50px;right:50px;top:490px">'),
    # verre
    ('<div class="vg" style="top:470px;padding:20px 0">', '<div class="vg" style="top:280px;padding:10px 0">'),
    # liste à points : deux colonnes au-delà de 5
    ('<div class="lp">${it.map(', '<div class="lp${it.length>5?\' deux\':\'\'}">${it.map('),
    # ouverture des maquettes en cercle depuis le visage (position dans l'image 16:9)
    ("const cy=(D.cou_y||1150)-330,o=1-Math.pow(1-cl(p/.55),5),f=1-Math.pow(1-cl(out/.38),3),r=1300*Math.min(o,f);n.style.clipPath=r>=1299?'none':`circle(${r.toFixed(1)}px at 540px ${cy}px)`",
     "const fc=D.face||[960,430],o=1-Math.pow(1-cl(p/.55),5),f=1-Math.pow(1-cl(out/.38),3),r=1300*Math.min(o,f);n.style.clipPath=r>=1299?'none':`circle(${r.toFixed(1)}px at ${fc[0]}px ${fc[1]}px)`"),
    # croix dessinée sur un plan
    ('<svg class="bx" viewBox="0 0 1080 1920"', '<svg class="bx" viewBox="0 0 1920 1080"'),
    ("${e.cadre==='carte'?'M330 720 L750 1100':'M250 640 L830 1280'}", "${e.cadre==='carte'?'M700 300 L1220 760':'M600 200 L1320 880'}"),
    ("${e.cadre==='carte'?'M750 720 L330 1100':'M830 640 L250 1280'}", "${e.cadre==='carte'?'M1220 300 L700 760':'M1320 200 L600 880'}"),
    # tailles adaptées à la largeur
    # 16:9 : le texte doit tenir au-dessus de la tête (sinon la 1re ligne sort de l'image par le haut)
    ("w.style.fontSize=Math.min(300,1320/L)+'px'",
     "w.style.fontSize=Math.min(280,2300/L,(e.tete||300)/((e.texte||'').split('|').length*.88))+'px'"),
    ("if(D.style!=='cote')w.style.fontSize=Math.min(150,1500/Math.max(L,1)/0.62)+'px'",
     "if(D.style!=='cote')w.style.fontSize=Math.min(170,2400/Math.max(L,1)/0.62)+'px'"),
    ("left:${(e.position||[790,560])[0]}px;top:${(e.position||[790,560])[1]}px", "left:${(e.position||[1290,110])[0]}px;top:${(e.position||[1290,110])[1]}px"),
    # sous-titres « cou » et « côté »
    ("capc.classList.add('cou');capc.classList.toggle('dark',full==='mq'&&!D._dk);capc.style.top=(full==='mq'?1600:(D.cou_y||1150))+'px';",
     "capc.classList.add('cou');capc.classList.toggle('dark',full==='mq'&&!D._dk);capc.style.top=(full==='mq'?968:(D.cou_y||600))+'px';capc.style.left='360px';capc.style.width='1200px';"),
    ("""    capc.classList.toggle('dark',full==='mq'&&!D._dk);capc.classList.toggle('gauche',full!=='mq'&&!!c&&c.cote==='gauche');
    capc.style.textAlign=full==='mq'?'center':'';
    capc.style.top=full==='mq'?'1600px':'800px';capc.style.left=full==='mq'?'90px':'';capc.style.width=full==='mq'?'900px':'';""",
     """    const bas=full==='mq'||full==='plan';  /* maquette ou plan plein écran : le visage n'est plus là, sous-titres en bas au centre */
    capc.classList.toggle('dark',full==='mq'&&!D._dk);const g=!bas&&!!c&&c.cote==='gauche';capc.classList.toggle('gauche',g);
    const fc=D.face||[960,430],ec=D.ecart||250;  /* sinon de part et d'autre du visage, à hauteur des yeux */
    capc.style.textAlign=bas?'center':'';
    capc.style.top=bas?'968px':(fc[1]-50)+'px';capc.style.width=bas?'1600px':'620px';
    capc.style.left=bas?'160px':(g?fc[0]-ec-620:fc[0]+ec)+'px';"""),
    ("if(c){cap.style.top=full==='mq'?'1480px':'1150px';", "if(c){cap.style.top=full==='mq'?'960px':'760px';"),
]


def main():
    src = (ICI / 'parole_overlay.html').read_text(encoding='utf-8')
    css = (ICI / 'calque_169.css').read_text(encoding='utf-8')
    s = re.sub(r'<style>.*?</style>', lambda m: '<style>\n' + css + '</style>', src, count=1, flags=re.S)
    for a, b in R:
        n = s.count(a)
        if n != 1:
            sys.exit(f'motif trouvé {n} fois (attendu 1) : {a[:100]}')
        s = s.replace(a, b)
    out = ICI / 'parole_overlay_169.html'
    out.write_text(s, encoding='utf-8')
    if '--verrou' in sys.argv:
        noyau = ZONE.sub('', s)
        (ICI / 'parole_overlay_169.noyau.sha256').write_text(hashlib.sha256(noyau.encode('utf-8')).hexdigest() + '\n')
        (ICI / 'parole_overlay_169.noyau.html').write_text(noyau, encoding='utf-8')
    print('ok', out)


if __name__ == '__main__':
    main()
