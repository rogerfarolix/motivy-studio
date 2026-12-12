# Guide du moteur de montage Motivy (pour tout agent : Gemini, Claude, Codex…)

Ce guide décrit **exactement** la façon dont les vidéos du créateur sont montées. Il est le résultat de dizaines
d'allers-retours avec lui : chaque règle ci-dessous corrige une erreur réelle. **Une règle de ce guide l'emporte
toujours sur ton goût, sur les modèles d'inspiration et sur les habitudes du web.** Si une règle te semble gêner,
demande au créateur avant de t'en écarter.

Entrées fournies par le créateur pour chaque vidéo : le rush (vidéo tournée), le script lu au téléprompteur, les
captures éventuelles, et un brief rempli (`BRIEF_VIDEO.md`).

---

## 0. Garde-fous automatiques (non contournables)

1. **Le noyau du calque `parole_overlay.html` est verrouillé** (empreinte `parole_overlay.noyau.sha256`). Tu ne
   modifies **aucun** style existant (`.mq`, `.kin`, `.chip4`, `.pillk`, `#capc`, couleurs…). Tes nouvelles scènes
   vont **uniquement** entre `/* ===== ZONE AGENT : DEBUT =====` et `FIN`, dans `SC_AGENT` et `ANIM_AGENT`.
   Copie de référence du noyau : `parole_overlay.noyau.html`.
2. **Préfère les scènes génériques** déjà conformes, où tu ne fais que remplir du texte :
   - `liste` : `tag`, `titre` (HTML, `<em>` pour l'accent), `items` [{`t`, `s`}], `pill` ; repères = un par item ;
   - `tableau` : `tag`, `titre`, `lignes` [[libellé, valeur]], `total` [libellé, valeur], `pill` ;
   - `citation` : `tag`, `texte`, `source` ;
   - plus `messages`, `contrats`, `troc`, `etiquette`, `article`, `deux_ia`, `sortie`, `reference`…
3. **`controle_regles.py <projet.json>`** est lancé automatiquement par `tuto_vertical.py` : s'il signale une
   erreur, **le rendu est refusé**. Il vérifie le noyau, les emojis, la palette, les sous-titres, le son, les zooms,
   les scènes, la taille des textes de tes scènes, les couleurs en dur, les chiffres inventés et les captures.
4. **Captures de commentaires** : `capture_commentaire.py <capture> <x0,y0,x1,y1 du commentaire> <zone à flouter>...`
   puis **regarde** l'aperçu `_apercu.jpg` (nom et photo flous, plus aucun menu Répondre/Supprimer).
5. **Prouve, ne déclare pas** : ton `RAPPORT.md` colle la sortie brute de `controle_regles.py`, de `verif_son.py`
   et de `ffprobe` (images du clip face, durée audio). Une affirmation sans sortie collée ne compte pas.
   (Le 24/11, un rapport disait « palette noir et blanc, fond opaque, capture recadrée » alors que la vidéo était
   bleu nuit et jaune, transparente, avec le menu Facebook visible.)

---

## 1. Les outils : utilise-les, ne les réécris pas

Tout est dans `publisher/videos/` (projet motivy). Le moteur sait déjà tout faire ; ton travail est surtout
d'écrire le fichier projet JSON et de **vérifier**.

| Outil | Rôle |
|---|---|
| `tuto_vertical.py <projet.json>` | Montage complet : vertical 1080x1920 par défaut, YouTube 1920x1080 avec `"format": "16:9"` et `"calque": "parole_overlay_169.html"` (coupe, synchro, sous-titres, calque, effets, son) |
| `calque_169.py [--verrou]` | Régénère le calque 16:9 depuis le calque vertical (après toute modification de celui-ci), puis repose son verrou |
| `test_calque_169.py <image_1920x1080.jpg> <dossier>` | Aperçu fixe de chaque scène 16:9 sur une image du rush, sans rendu |
| `parole_overlay.html` | Calque (sous-titres, cartes, maquettes `SC`, plans) : rendu image par image |
| `phrases.py <projet.json> auto 0.2` | Silences réels + transcription **phrase par phrase** (repérer les reprises) |
| `verif_son.py <projet.json>` | Son monté seul : pauses restantes + transcription + « DOUBLON PROBABLE » |
| `stt.py` | Transcription locale (faster-whisper) : `"transcription": "local"` dans le projet et dans `face` |
| `miniature.py <config.json>` | Miniatures 9:16 / 4:5 / 16:9 |
| `sfx_gen.py` | Bibliothèque d'effets sonores libres de droits (`assets/sfx/`) |
| `controle_regles.py <projet.json>` | Règles du créateur, AVANT rendu (aussi lancé par `tuto_vertical.py`) |
| `capture_commentaire.py` | Recadre et floute une capture de commentaire |
| `detourer.py <url> <dossier> <nom>` | Vraie photo d'objet détourée (fond transparent) pour la scène `objets` |
| `lottie_prendre.py <url> <dossier> <nom> --nb` | Animation Lottie vérifiée, en gris, avec aperçu, pour la scène `anim` |
| `miniature_pro.py <config.json>` | Miniature 9:16 + 4:5 dans le style « motion » (tuiles en verre, mot surligné) |
| `verif_livrable.py <projet.json> <video.mp4>` | Toute la vérification finale en une commande (`VERIF_<nom>.md` + planche) |

Projet modèle (à copier pour une nouvelle vidéo) : `projets/materiel_commencer_v2.json` (motion design validé par
le créateur le 24/11/2026). Les autres projets sont d'anciennes vidéos dont les médias ont été supprimés.
**Ne modifie jamais le style partagé du calque (sous-titres, couleurs par défaut) pour une vidéo** : ajoute une
option ou une scène. Une modification du style par défaut change toutes les vidéos suivantes du créateur.

---

## 2. Déroulé obligatoire (dans cet ordre, sans en sauter)

1. **Inventaire** : `ffprobe` de chaque fichier. Les rushes du créateur sont en portrait 4K 30 i/s.
2. **Sens de l'image** : extraire une image et lire un texte (t-shirt, affiche). Texte à l'envers = `"miroir": true`
   (caméra frontale). C'est le cas de presque tous ses rushes : vérifie à chaque fois, ne suppose pas.
3. **Position du visage** sur l'image retournée → `"visage": [x, y]` en coordonnées 1080x1920.
4. **Reprises (l'étape que tu as ratée sur camera_aise et deja_dit : le créateur l'a vu tout de suite)** :
   - mets le texte du téléprompteur dans le projet : `"script": "..."` (le contrôleur refuse sans) ;
   - `phrases.py`, puis `reprises.py <projet.json>` : liste des zones suspectes (répétition, hors script, mot étiré) ;
   - CHAQUE zone passe à la loupe : `reprises.py <projet.json> <de>-<a>` (mots isolés + énergie du son). Repère la
     1re prise et le silence (< -45 dB) juste avant la bonne prise. `"supprimer": [début 1re prise - 0,1, fin du
     silence - 0,03]` : on garde la DERNIÈRE prise, on ne coupe jamais dans un mot ;
   - une zone écartée (fausse alerte) est notée dans le RAPPORT avec ce que montre la loupe ;
   - **« mot étiré » = presque toujours une reprise cachée** : ne l'écarte qu'après avoir passé CHAQUE bouffée de son
     (entre deux silences < -45 dB) à une loupe étroite (0,5 à 1,5 s). Une loupe large « lisse » encore la reprise :
     Claude a ainsi laissé passer « Tu sais, il… Tu sais, il y a » et « trouvé ou… ou quelque chose » ;
   - après chaque coupe, relis la JONCTION dans le son monté (`work/verif.wav`) : un reste de la 1re prise s'entend
     comme un mot parasite (« Laravel qui est-ce qu'on… ») : repousse la borne jusqu'au silence suivant ;
   - passage en anglais : loupe avec `--en` (en français, Whisper le « traduit » et cache la reprise). Erreur réelle
     « authorized to work in… to work in this country » écarté à tort comme « pause naturelle » ;
   - **sous-titres** : après les coupes, `reprises.py <projet.json> --sous-titres` compare les mots affichés au
     script. Mot manquant = Whisper l'a daté dans la zone coupée (la 1re prise) : recale son temps dans
     `work/transcript.json` sur la bonne prise (temps de la loupe). Faute (« Calavie », « organisé ») :
     `face.corrections` (`"mot@temps": "remplacement"`, `""` pour effacer). Texte inventé en fin de rush
     (« Sous-titrage Société Radio-Canada ») : le retirer de `work/transcript.json` ;
   - exemples réels : « on n'attend pas de toi, on n'attend pas de toi » [84,2 ; 86,27] ; « Et surtout ne… ne… et
     surtout ne cherche pas » [72,5 ; 74,9] ; « Je reprends » [0 ; 5,8] ; « est-ce que ça va arrêter ? est-ce qu'on
     va arrêter » [37,45 ; 39,46] ; « ils te suivent aussi pour la manière, ils te suivent aussi pour ta manière »
     [25,4 ; 27,93]. Une coupe mal placée laisse un bégaiement (« Et sur… et surtout ») : relire le passage après.
5. **Comparer au script** fourni : tout mot du script absent du montage = mot coupé ; tout mot en trop = reprise.
6. `verif_son.py` : objectif **zéro pause de plus de 0,3 s** et **aucun DOUBLON non voulu**. Ne lancer le rendu
   qu'après.
7. **Écrire les évènements** (§ 5) avec des repères **par le texte** (`"de": "regarder cette vidéo"`), dans l'ordre
   chronologique. Tester à blanc avec `Finder` (voir `tuto_vertical.py`).
8. **Rendu** (`tuto_vertical.py`), puis `verif_livrable.py` (§ 8). Livrer seulement si tout est vert.

### Économie (obligatoire : le créateur paie chaque lecture et chaque rendu)
- Ne relis pas les fichiers en entier : `grep` / lecture d'un passage. Ne réécris jamais un outil existant.
- Ne lance **aucun rendu complet** avant que `controle_regles.py` dise OK : un rendu raté coûte 10 minutes.
- Teste une scène seule sur une image (calque + `seek(t)` + capture), pas en rendant toute la vidéo.
- Une vérification = `verif_livrable.py`, puis un seul regard sur la planche. Pas d'extractions d'images en série.
- `verif_son.py` ne se relance que si la découpe a changé (`--sans-son` sinon).
- Une seule version livrée par demande. Si un contrôle échoue 3 fois sur le même point : arrête et explique.
- Le RAPPORT tient en 30 lignes : changements faits, sources et licences des images et animations, verdict de
  `VERIF_<nom>.md` copié tel quel. Pas d'auto-félicitations.

---

## 3. Coupe, rythme, son

- Pauses : `"pause_min": 0.2, "garde": [0.12, 0.24]`, `"vitesse": 1.0`. Seuil **`"seuil_db": "auto"`** (bruit de fond du rush + 14 dB). Un seuil fixe de -50 dB a COUPÉ DES MOTS sur un rush enregistré bas (voix à -34 dB) : « work from » et « pouvez » perdus. `verif_livrable.py` échoue maintenant si des mots du script manquent dans le son monté (« MOTS PERDUS »).
  (silences mesurés en RMS par `phrases.py`). **Ne monte pas le seuil à -42** : on coupe des fins de mots.
- Débit naturel : `"vitesse": 1.0` (le créateur trouvait 1.05 trop rapide). Jamais d'accélération sans sa demande.
- **Pas de zoom rapproché** (le créateur : « oublie les zooms »). Cadrage : `"zoom": [1.12, 1.26]` alterné aux fins de
  phrase, rien de plus proche. Pas de `punchs`.
- Son : `"voix_filtre": "pro"` (RNNoise + égaliseur + de-esser + compression + -14 LUFS). Ne remplace pas RNNoise par
  `afftdn` : il débruite moins bien.
- **Voix captée de loin** (téléphone posé à 2 m, voix à -35 LUFS ou moins) : `"voix_filtre": "douce"` (sans RNNoise,
  compression légère, aucune coupure dans la voix), `"pause_min": 0.35`, `"garde": [0.22, 0.32]`. Avec « pro » sur
  ce genre de rush, le son « coupe et remonte » pendant la parole. Au mixage final : gain fixe mesuré puis limiteur,
  jamais de normalisation dynamique (`loudnorm` en une passe fait pomper la voix).
- **Accélérer un passage** (débit plus naturel, moins « lu ») : dans une partie,
  `"accelerer": [["premiers mots du passage", "derniers mots", 1.05]]`, vitesse entre 1.00 et 1.10. La vitesse ne
  change qu'entre deux morceaux, donc dans une pause, jamais au milieu d'une phrase.
- **Reprises courtes** (« quelqu'un… quelqu'un du marketing ») : la transcription du rush entier les efface. Pour
  chaque zone signalée par `reprises.py` (mot étiré, silence dans un mot) et chaque fin de vidéo : loupe
  `reprises.py <projet> 30.0-33.0`, puis couper la première prise dans `supprimer`. `reprises.py --retranscrire`
  réécrit `transcript.json` : restaurer `transcript.avant_retranscription.json` avant le rendu.
- Effets sonores : discrets (whoosh à l'entrée d'une maquette, tick sur les cartes mot par mot, ding final).
  **Pas de « pop » sur les sous-titres** (le créateur ne le veut pas).
- Musique : jamais un titre commercial intégré (détection des plateformes). Piste libre seulement, sous les parties
  sans voix.

---

## 4. Sous-titres : le style validé « cou » (défaut depuis le 01/12/2026, ne pas réinterpréter)

`"sous_titres": "cou"` : **blancs**, Inter 700, 56 px, casse normale, contour et ombre sombres (lisibles sur la chemise claire).
- **Centrés au niveau du cou**, juste sous le menton : hauteur mesurée automatiquement (`hauteur_cou`, silhouette rembg) ou forcée par `"sous_titres_y"`.
- **Jamais contre les bords** : zone de 130 px à 950 px (boutons TikTok à droite).
- **Une seule ligne** (22 caractères max par groupe), sinon elle touche le micro. Aucune couleur, aucun mot-clé géant, rien en oblique.
- Les **mots derrière la tête** (`derriere`) restent : le créateur les adore.

### Ancien style « côté » (encore accepté)

Référence : une vidéo de créateur au style « côté ». Ancien défaut : `"sous_titres": "cote"`.

- **Blancs**, police **Inter 500** (fine), **44 px**, casse normale (**pas de majuscules**), ombre douce.
- **Des deux côtés du visage, à hauteur des yeux** (`y 800` en 1080x1920) : alternance gauche (`left: 40px, width: 270px`, aligné à droite) ↔ droite (`left: 695px, width: 235px`, s'arrête à `930 px` pour préserver les **150 px** des boutons TikTok).
- **Coupure contrôlée :** 2 à 3 mots et **14 caractères max par groupe** (`caps_accent` dans `tuto_vertical.py`), remplacés au fil de la voix.
- **Aucune couleur, aucun mot-clé géant, aucun jaune, aucun contour épais.**
- Sur une maquette claire : même texte en sombre, sous la maquette (y 1480). Sur un plan vidéo plein écran : en bas.
- Cartes plein écran « mot par mot » (`kinetic`) : 2 mots à la fois, 78 px, centrés.
- Corriger les mots mal transcrits (`"corrections"`, y compris `"mot@temps"`) : noms propres, chiffres.

Erreur à ne pas refaire (vidéo « matériel pour commencer », 23/11) : sous-titres jaunes #FFE600 en majuscules,
34 px, centrés sur le torse, un seul mot à la fois. C'est le contraire du modèle.

---

## 5. Habillage : maquettes, illustrations, animations

**Palette par défaut (01/12/2026) : `"palette": "roger"`** = noir et blanc sobre + **sa couleur phare en accent**
(bordeaux `#872323` de son portfolio roger.nealix.org, pêche `#f3a48e` sur fond sombre) pour les compteurs, graphiques,
traits et pastilles. Jamais en grands aplats. `"nb"` reste accepté. L'ambiance complète bordeaux/crème (« chocolat ») est refusée ;
le bleu nuit + jaune aussi. Une autre couleur seulement si le brief le demande (ex. orange #FF5A1F pour WhatMedia).

Types d'évènements disponibles (calque `parole_overlay.html`) :
- **Effets automatiques (01/12/2026)** : les maquettes s'ouvrent en **cercle depuis le visage** et s'y referment
  (règles motion-design : 0,55 s / 0,38 s) ; le mot en `<em>` des titres reçoit un **trait de marqueur** bordeaux dessiné
  (bloc HyperFrames marker-highlight) ; les mots `derriere` reçoivent **un reflet** vertical (bloc text-shimmer).
- **Vrais sons** : `"sons": "externe"` dans le projet. Le moteur écrit `work/cues_sons.json`, puis real-sfx pose de vrais
  sons (bibliothèque `assets/sons_reels/`, faite avec earshot) : `from_cues.py work/cues_sons.json --video RENDU --out
  cues.json --ui library --tone airy`, `mix.py cues.json --out final.mp4 --voice-safe`, `critique.py`, puis mastering
  `loudnorm=I=-14:TP=-1.5`. Openverse limite les requêtes anonymes : sons et images CC0 uniquement, sans contournement.
- **Scènes motion « pro »** (01/12/2026, fond noir, halo bordeaux, carte en verre avec reflet) : `maquette` + `scene` :
  `compteur` (`valeur`, `depart`, `prefixe`, `suffixe`, `anneau: true` + `max`, `etapes: [18, 54, 90]`, `legende`),
  `barres` (`items: [{t, v}]`, `unite`, `fort`), `courbe` (`points`, `fin`, `legende`), `verre` (`items` = liste qui
  s'active, une ligne par `reperes_mots`). **Uniquement des chiffres dits par le créateur** (sinon `source` vérifiée). 10 s max.
- `kinetic` : phrase choc, 2 mots à la fois sur fond blanc (mots remplis depuis la transcription).
- `maquette` + `scene` : scènes dans `SC` (téléphone de messages `messages`, pastilles `contrats`/`troc`/`brief`,
  étiquette qui se retourne `etiquette`, article dans un téléphone `article`, comparatif `deux_ia`, etc.).
  Nouvelle scène = l'ajouter dans `SC` **et** son animation dans `seek`.
- `plan` : vidéo d'appoint plein écran (convertir d'abord en H.264 1080x1920 `-g 1`), avec un texte en grand.
- `commentaire` : vraie capture de commentaire, **nom et photo floutés**, recadrée sur le seul commentaire
  (affichée en carte plein écran, scène `capture`).
- Scènes génériques à préférer : `liste`, `tableau`, `citation`, `objets` (vraies images détourées), `anim`
  (animation Lottie), `capture`.
- `cta`, puis partie `fin` (2 à 4 mots, signature « le créateur »).

Règles de lisibilité (le spectateur regarde sur un téléphone) :
- Texte d'une maquette : **jamais moins de 30 px**, titres 58 à 66 px. Si tu dois réduire, enlève du texte.
- La maquette occupe la hauteur utile (de 420 à 1600 px). Pas de carte minuscule perdue en haut.
- Fond de maquette **opaque** (pas de visage fantôme derrière).
- Un élément apparaît **au mot près** quand le créateur le dit (`reperes_mots`).
- Zones de sécurité TikTok/Reels : rien d'important au-dessus de 140 px, dans les 150 px de droite, ni en bas à
  gauche sous 1550 px.

Règles de contenu (non négociables) :
- **Aucun emoji dans un texte** (seulement l'évènement `emoji` animé, 3 maximum), **aucun tiret cadratin, aucun texte en oblique** (pas d'italique, pas de rotation, pas de barre en
  biais), dans tout ce qui s'affiche.
- **Ne rien inventer** : chiffres, prix, noms, citations viennent du script, des captures ou d'une source vérifiée
  (et la source s'affiche). Un exemple fictif est marqué « Exemple ». Erreur à ne pas refaire : prix inventés
  (« Caméra 4K 1 200 000 FCFA », « Micro 350 000 FCFA ») alors que le script ne les donne pas.
- Pas d'image protégée (jeu, film, logo de marque) : utiliser la capture d'un article de presse, ou demander au créateur.
- Vie privée : flouter noms, photos de profil, contacts, galerie, adresses e-mail.
- Police : Inter partout (SF Pro n'est pas licenciable).

**Le motion design du créateur (référence : `publications_ready/templates_motion/template1.mp4`)** : le créateur reste
à l'écran et le décor vit autour de lui. À chaque phrase, demande-toi : « qu'est-ce qu'on pourrait VOIR ici ? »
Un objet, un geste, une émotion, un logiciel, un mot fort. Vise **un visuel toutes les 5 à 8 s**, en alternant :
- `derriere` : 1 ou 2 mots géants **derrière la tête** du créateur (il est détouré automatiquement, image par image).
  `{"type": "derriere", "de": "...", "a": "...", "texte": "ZÉRO|STUDIO", "y": 300}` (`|` = ligne ; mots dits
  par le créateur ; noir par défaut, `"clair": true` sur un fond sombre). 2 à 3 par vidéo, 1,5 à 3 s chacun.
  **Placement automatique** : ne mets PAS de `y`. Le moteur MESURE le haut réel de la tête sur le détourage du créateur
  pendant l'évènement (le créateur bouge : une position fixe cachait « AUTORISÉE ») et place le texte pour que la tête recouvre le bas de la
  dernière ligne. Si besoin, `"tete": 650` (haut de la tête en pixels) ajuste. Vérifie sur la planche des
  évènements (`planche_evenements_<nom>.jpg`) : texte lisible ET tête devant les lettres.
- `emoji` : emoji animé (Noto, Google) qui arrive en glissant, grossit, s'anime, puis devient translucide.
  `{"type": "emoji", "de": "...", "a": "...", "emoji": "1f60a"}` (code Unicode hexadécimal ; 1f60a sourire,
  1f605 rire gêné, 1f914 réflexion, 1f648 singe qui se cache, 1f4b8 argent qui s'envole, 1f525 feu, 1f680 fusée,
  2705 coche). Sur une émotion ou un trait d'humour (« Mais franchement, oui et non »). **3 maximum**, 1,5 à 2,5 s.
  Licence CC BY 4.0 : ajouter « Emojis animés : Noto Emoji (Google), CC BY 4.0 » à la description.
- `objets` avec **icônes** : `"items": [{"icone": "camera", "t": "Des caméras"}]` (icônes Lucide, libres :
  liste sur lucide.dev/icons, nom en anglais : camera, mic, lamp, smartphone, headphones, image, monitor,
  wallet, clapperboard, video...). C'est la solution par défaut quand le créateur nomme des objets.
- `plan` dans un cadre, avec zoom doux sur la zone utile (comme un enregistrement d'écran « intelligent ») :
  `{"type": "plan", "media": "...", "cadre": "navigateur" | "telephone", "url": "...", "texte": "VS Code",
  "zooms": [{"t": 1.0, "x": 0.25, "y": 0.3, "s": 1.8}]}` (`t` en secondes depuis le début du plan ; `x`, `y` =
  point visé de 0 à 1 ; `s` = grossissement). Seuls les écrans zooment, **jamais le visage du créateur**.
- Effets sonores discrets (déjà réglés bas dans le moteur) : ne pas les monter.

**Flou du décor** : `face.flou_fond: "auto"` (défaut du mode Motion le créateur). Le moteur mesure la netteté du décor
(hors silhouette) : s'il est net (le créateur a oublié de flouter à la prise de vue), flou « portrait » léger ; le créateur ET
son micro restent nets. Valeur fixe possible (`9` léger, `14` marqué) ou `0` pour ne rien faire.

**Avatar 3D du créateur** (sprites faits avec Gemini : `assets/avatar_roger/`) : `{"type": "avatar", "de": "...",
"a": "...", "expression": "parle" | "choc", "cote": "gauche" | "droite"}`. « parle » : l'avatar monte du bas et sa
bouche suit le volume réel de la voix du créateur (comme s'il parlait avec lui) ; « choc » : réaction surprise avec
tremblement. 1 ou 2 par vidéo, 2 à 5 s, sur un aparté, une conclusion ou une mise en garde. Pas du même côté que
les sous-titres quand ils sont proches.

**MONTRER LE SUJET (obligatoire)** : si le créateur parle d'un documentaire, d'un site, d'une appli, d'un outil, d'un
article ou d'une offre, ce sujet DOIT apparaître à l'écran. Erreur réelle (alphago) : une vidéo sur un documentaire
sans jamais montrer le documentaire. Outil : `python publisher/videos/capture_web.py <url> <assets>/<nom>.mp4 [durée]
[défilement_px]` (Playwright filme la vraie page, bannières cookies refusées), puis regarder `<nom>_apercu.jpg` et
l'utiliser en `{"type": "plan", "media": "<nom>", "cadre": "navigateur", "url": "site · titre", "texte": "...",
"zooms": [{"t": 0.6, "x": 0.36, "y": 0.5, "s": 1.45}]}` (zoom doux sur la zone utile). Page OFFICIELLE de préférence
(chaîne de l'éditeur, site de l'outil). Aucune donnée personnelle visible.

**Vraies images d'objets (obligatoire dès que le créateur nomme un objet concret : micro, écouteurs, lumière, téléphone…)** :
1. Chercher une photo libre de droits de l'objet seul, de face, sur fond uni : Pexels, Pixabay, Unsplash (gratuits,
   sans attribution), sinon Wikimedia Commons (licence à vérifier, citer l'auteur si CC BY). Objet compact de
   préférence (un câble fin se détoure mal).
2. `python publisher/videos/detourer.py <url> <dossier assets du projet> <nom>` : fond transparent, recadré.
   **Regarder** `<nom>_apercu.jpg` (damier) ; refaire avec une autre photo si des bords restent sales.
3. Scène `objets` (1 à 4 objets, ils apparaissent un par un au mot près et flottent doucement) :
   `{"type": "maquette", "scene": "objets", "de": "...", "a": "...", "tag": "...", "titre": "...",
   "items": [{"media": "micro", "t": "Le micro de tes écouteurs", "s": "suffit pour commencer"}],
   "reperes_mots": ["écouteurs"], "pill": "..."}` (le `media` pointe vers un `*_detoure.png` dans `medias`).
   Un prix ne s'affiche (`"s"`) que si le créateur le dit. Chaque photo porte `"licence"` : domaine public, CC0,
   Pexels, Pixabay, Unsplash ou photo du créateur. **Pas de CC BY / CC BY-SA** : dans ce cas, une icône.
4. Capture de commentaire : `{"type": "commentaire", "media": "...", "de": "...", "a": "...", "tag": "...",
   "titre": "..."}` (carte plein écran ; `media` = le `*_floute.png`).

**le créateur doit rester à l'écran** : habillages plein écran (maquette, plan, commentaire, kinetic) **50 % de la durée
au maximum**, **10 s maximum** chacun, et toujours un retour face caméra entre deux habillages. Le contrôleur bloque
sinon. Erreur à ne pas refaire (v3) : 65 % de maquettes, un tableau de 12 s, le créateur visible 1 image sur 5.

**Animations Lottie (scène `anim`)** : une petite animation dessinée qui illustre UNE idée (une ampoule qui
s'allume, un micro, une coche, un téléphone qui vibre).
1. Chercher sur lottiefiles.com (gratuites, licence Lottie Simple) : style plat, sans texte, sans fond si possible.
2. `python publisher/videos/lottie_prendre.py <url .json ou .lottie> <dossier assets> <nom> --nb` (`--nb` = gris,
   palette du créateur) ; **regarder** `<nom>_apercu.png` (6 images de l'animation).
3. `{"type": "maquette", "scene": "anim", "lottie": "<clé medias du .json>", "de": "...", "a": "...", "tag": "...",
   "titre": "...", "legende": "...", "pill": "...", "boucle": true, "vitesse": 1}`. Elle se joue image par image,
   calée sur la vidéo. Le contrôleur refuse les couleurs vives (sans `--nb`) et les calques de texte.
4. Au plus 2 animations par vidéo : c'est une respiration, pas un dessin animé.

**Ressources libres (motion, vidéos, sons)** :
- Plans vidéo : Pexels Videos, Pixabay Videos (dont **Pixabay Slow Motion** : `pixabay.com/fr/videos/search/slow%20motion/`, licence Pixabay gratuite, usage commercial sans attribution), Mixkit (licence gratuite, usage commercial). Pour un B-roll slow motion : convertir en H.264 `1080x1920` `-g 1`, `1,5` à `3 s` sous la voix, sans logo/marque, sans texte parasite et sans visage identifiable en gros plan.
- Effets sonores : Mixkit SFX, Pixabay Sound Effects, Freesound (filtre CC0). Normaliser à -8 dB sous la voix.
- Animations : LottieFiles, directement en scène `anim` (ci-dessus).
- Courbes et principes d'animation (`ANIM_AGENT`) : s'inspirer de `github.com/motiondivision/motion` (licence MIT) pour des ressorts (*spring*), rebonds et enchaînements (*stagger*) déterministes dans `ANIM_AGENT` de `parole_overlay.html` — uniquement en JS pur piloté par `t` (`seek(t)`), sans import React ni `requestAnimationFrame`, et sans jamais toucher au noyau verrouillé.
- Ressources à **écarter** : plateformes à abonnement payant (ex. Magnific AI, sans licence commerciale en gratuit), dépôts iOS/Swift (`CosmicMind/Motion`, hors stack) et dépôts recherche sans licence commerciale (`snap-research/articulated-animation`).
- Les « packs » After Effects / Premiere ne sont pas utilisables tels quels ici (ils exigent ces logiciels).
- Toujours noter la source et la licence de chaque fichier dans le RAPPORT.

Illustrations générées (si tu sais générer images ou vidéos) : bienvenues pour les plans d'appoint et les objets
(icônes 3D, photos d'objets), **sans texte incrusté**, dans la palette, et jamais pour montrer un fait (un écran,
un chiffre, une personne réelle). Un plan généré dure 1,5 à 3 s, sous la voix.

---

## 6. Ce que tu prends dans les modèles d'inspiration (`publications_ready/templates_motion`)

Les modèles servent pour **le rythme et les idées de scènes**, pas pour le style des sous-titres ni les couleurs.
- Modèle 1 (publicité « Opus ») : rythme rapide, mots géants plein écran, enregistrements d'écran. À doser : une ou
  deux cartes plein écran par minute, pas plus.
- Modèle 2 (« contractors ») : icônes 3D sur fond uni, listes numérotées, pastilles avec icônes, CTA en pastille.
- `template3.mp4` est une copie exacte de `temaplte2.mp4`.
- Le **style des sous-titres** vient **uniquement** de la référence Mathieu Junior (§ 4).

---

## 7. Format Motion.md : écris le plan de montage avant de toucher au JSON

Inspiré d'OpenMotion (github.com/nexu-io/openmotion). Avant le JSON, écris (et montre au créateur si le brief le
demande) le plan plan par plan :

```
## Plan 3 · maquette « messages » · « Des gens qui… sur mon parcours »
Ce qu'on voit : téléphone, 3 messages qui arrivent (marqués Exemples)
Apparitions : message 1 sur « Des gens », 2 sur « leur projet », 3 sur « mon parcours »
Son : whoosh à l'entrée
Sous-titres : sombres, sous la maquette
Source des contenus : script (aucun chiffre)
```

Puis traduis chaque plan en évènement JSON. Un plan sans source pour ses chiffres ou ses noms n'est pas montable.

---

## 8. Vérifications avant de livrer : UNE commande

```
python publisher/videos/verif_livrable.py <projet.json> <video.mp4>
```
Elle lance `controle_regles.py`, `verif_son.py`, `ffprobe` (1080x1920, son 48 kHz, image = son), fabrique
`planche_<nom>.jpg` (24 images) et compte les images où le créateur est visible (au moins 12/24). Elle écrit tout dans
`VERIF_<nom>.md`. Ensuite, **une seule fois**, regarde la planche : sous-titres lisibles, rien de coupé ni de penché,
captures, objets et animations bien visibles, flous en place. Dis honnêtement ce qui n'a pas pu être vérifié.

---

## 9. Livrables

- `publisher/publications_ready/<projet>/<projet>.mp4` (1080x1920, 30 i/s, H.264 + AAC, -14 LUFS)
- Miniature EN COULEUR (le créateur : « pourquoi toujours noir et blanc ? ») : `"fond"` sombre teinté + `"halo"` et `"accent"`
  de la couleur du sujet (bleu tech, rouge, vert…), logos (`"logo"`) dans leur vraie couleur de marque, icônes avec
  `"couleur"`. La palette noir et blanc reste celle de la VIDÉO, pas des miniatures. Exemple validé :
  `publications_ready/alphago/miniature_pro.json`.
- Miniature : `miniature_pro.py <config.json>` (le créateur détouré, tuiles d'icônes en verre, titre avec mot surligné ;
  modèle : `publications_ready/materiel_commencer_v2/miniature_pro.json`). Méthode, en 2 rendus maximum :
  1. extraire 8 images du rush (une planche) et choisir : regard caméra, geste, bouche peu ouverte ;
  2. titre = idée de la vidéo avec les mots du créateur : surtitre (question ou contexte, 3 à 5 mots), titre en
     2 lignes courtes dont le « mot » surligné ; pastille de 1 ou 2 mots ; 3 à 5 tuiles (icônes Lucide ou logos
     Simple Icons des outils cités) autour de la tête, 1 ou 2 floues et `derriere` pour la profondeur ;
  3. vérifier `miniature.png` ET `miniature_4x5.png` (grille Instagram) : tête entière, titre lisible.
- Description (TikTok/Reels/Shorts), accroche LinkedIn, commentaire à épingler (lien vers toute vidéo citée)
- Rien n'est publié ni programmé sans le feu vert du créateur.

---

## 10. Pipeline Motion Design pur & Avatar 3D Lip-Sync (sans rush face-cam)

Pour les vidéos musicales, parodies, promos et explainers **100 % motion design** (sans face-caméra tourné pour la vidéo) :
- Suivre le guide dédié [GUIDE_MOTION_HYPERFRAMES.md](GUIDE_MOTION_HYPERFRAMES.md) (caméra continue 2.5D/3D, typo cinétique mot à mot sur `stt`, zéro grille carrée, zéro italique, zéro barre de sous-titre redondante).
- Réutiliser directement les sprites alignés de l'avatar 3D du créateur dans `publisher/videos/assets/avatar_roger/` (`closed`, `ah`, `oh`, `ee`, `shock`), ou régénérer/aligner un nouvel avatar avec `python publisher/videos/avatar_align.py`.
- Projet modèle de référence : `videos/claudes-plan/`.
