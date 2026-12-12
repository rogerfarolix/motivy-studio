# Projet d'exemple

Essaie Motivy sans te filmer : un rush de 38 secondes, tourné au téléphone, monté en YouTube 16:9.

```bash
python scripts/exemple.py
```

Sous Linux depuis Git : `python/venv/bin/python scripts/exemple.py`.

Le script télécharge le rush une fois (9 Mo, vérifié par son empreinte SHA-256), prépare le projet dans
`~/.motivy/exemple/` et lance le montage complet. La vidéo sort dans `~/.motivy/exemple/rendus/exemple.mp4`.
Compte quelques minutes, plus au premier lancement : les modèles de transcription et de détourage se téléchargent.

## Ce que montre l'exemple

Le rush est brut : des blancs, une voix captée à deux mètres, et une reprise à la fin (« c'est de ne pas… c'est de ne
pas être obligé d'accepter »). Le projet [`projet.json`](projet.json) montre comment Motivy s'en occupe :

| Réglage | Effet |
|---|---|
| `"format": "16:9"` et `"calque": "parole_overlay_169.html"` | montage YouTube 1920 x 1080 |
| `"voix_filtre": "douce"`, `"pause_min": 0.35` | voix lointaine traitée sans hacher la parole |
| `"supprimer": [[35.05, 36.2]]` | coupe la première prise de la reprise |
| `"corrections"` | corrige deux mots mal transcrits dans les sous-titres |
| `"accelerer"` | accélère légèrement l'énumération, dans les pauses seulement |
| `evenements` | mots derrière la tête, page « à éviter », emojis |

Le profil [`profils/exemple`](../profils/exemple) n'exige aucun vrai plan : les plans des banques d'images ne peuvent
pas être redistribués avec le dépôt. Pour tes vidéos, ton IA en ajoute (Pixabay, Mixkit, captures de sites).

## Le confier à ton IA

`python scripts/exemple.py --plan` prépare le projet sans le rendre. Dis ensuite à ton IA : « ouvre le projet
d'exemple de Motivy (~/.motivy/exemple/projet.json), propose-moi d'autres scènes, puis fais le rendu ».

<sub>Rush : extrait d'une vidéo de Roger Gnanih, fourni pour essayer Motivy. Il n'est pas couvert par la licence du
code : merci de ne pas le republier ni de le réutiliser dans d'autres contenus.</sub>
