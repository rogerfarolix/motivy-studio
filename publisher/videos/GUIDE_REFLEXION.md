# Guide de réflexion : de chaque phrase à la bonne animation

À lire AVANT de choisir les habillages d'une vidéo face caméra. Le guide du moteur explique comment l'utiliser, ce guide-ci
aide à choisir quoi montrer. L'image doit montrer ce que la personne dit, au moment où elle le dit, et se
comprendre sans le son.

## 1. Méthode, phrase par phrase

1. Découper le script en phrases (le téléprompteur, pas la transcription).
2. Pour chaque phrase, trouver sa **nature** (tableau ci-dessous). Une phrase peut ne rien demander : le visage
   du créateur suffit souvent, et c'est bien.
3. Choisir l'animation qui correspond à la nature, puis la source (vrai plan, icône 3D, capture...).
4. Vérifier le rythme et les quotas (section 3), puis la liste de contrôle (section 5).

## 2. Nature de la phrase et animation à faire

| Ce que dit la phrase | Ce qu'on montre | Dans le moteur |
|---|---|---|
| Un objet concret (micro, ordinateur, passeport) | La vraie chose, jamais une icône au trait | photo détourée (`detourer.py`) ou icône 3D (`"icone3d": "laptop"`) dans `objets` |
| Une situation, une action (travailler de chez soi, entrer dans un bureau) | Un vrai plan vidéo | `plan` + `"cadre": "carte"` (Mixkit, `stock_pixabay.py`) |
| Une négation : « sans X », « pas besoin de X », « ce n'est pas X » | Montrer X, puis le barrer | `plan` + `"barre": true` (croix qui se dessine) |
| Un conseil « évitez X », « trop de X » | Une page pleine de X qui défile, puis l'icône interdit | `maquette` `interdit` (`"mots"`, `"caractere"` : code du caractère en excès, ex. `2014`) + `"icone3d": "prohibited"` |
| Une énumération annoncée (« 10 points », « 3 expressions ») | Une liste aux lignes cachées, dévoilées une à une, puis la liste complète à capturer | `maquette` `liste_points` : un évènement par point annoncé (`"jusqu_a": k`, 2 à 3 s), puis un dernier `"final": true` avec `"pill": "Fais une capture d'écran"` |
| Un chiffre prononcé | Le chiffre qui défile | `compteur` (`"anneau": true` pour une progression ou un pourcentage) |
| Une évolution, un résultat dans le temps | Une courbe qui se dessine | `courbe` (sans chiffre inventé) |
| Une comparaison de quantités | Des barres qui montent | `barres` (seulement des chiffres dits ou sourcés) |
| Une liste de vérifications, de bonnes pratiques | Des interrupteurs qui s'allument | `verre` (un `reperes_mots` par ligne) |
| Un site, un outil, une appli cités | La vraie page, filmée | `capture_web.py` (ajouter `--mobile` pour un téléphone), `plan` cadre `navigateur` ou `telephone` |
| Une émotion, une réaction, un mot fort | Un emoji animé qui surgit près de la tête | `emoji` (ou groupe `"emojis": [...]`, un emoji par mot) ; `avatar` pour un choc |
| Le concept clé d'une partie | Le mot géant derrière la tête | `derriere` |
| Une commande à taper, une citation | Le texte exact | `citation` |

Questions à se poser pour chaque phrase :
- **Qu'est-ce que le spectateur verrait si c'était un film ?** Si la réponse est « une personne qui fait quelque
  chose », c'est un vrai plan, pas une icône.
- **La phrase dit-elle « non » à quelque chose ?** Alors montrer la chose et la barrer.
- **La phrase annonce-t-elle une suite ?** Alors une liste qui se remplit au fil de la vidéo.
- **Le spectateur voudra-t-il garder l'information ?** Alors un écran récapitulatif à capturer.

## 2 bis. Ancres de texte ("de", "a", "reperes_mots")

Les ancres sont cherchées par **début de mot** : « 1. » trouve aussi « 10 », « 4. » trouve « 404 ». Ne jamais ancrer
sur un numéro seul : prendre les mots du titre qui suit (« identité visuelle », « expérience utilisateur »).

## 3. Rythme et quotas (vérifiés par le contrôleur)

Les valeurs viennent du profil du créateur (`regles` dans `profil.json`). Celles ci-dessous sont celles du profil
d'exemple `roger` ; le profil par défaut est plus souple.

- Un visuel toutes les 5 à 8 secondes, seulement sur les phrases qui s'y prêtent.
- Toujours revenir au visage entre deux habillages plein écran ; 10 s maximum chacun, 50 % de la vidéo maximum
  (valeurs du profil du créateur).
- Une seule scène blanche à icônes au trait par vidéo (`scenes_icones_max`). Tout le reste : vrais plans, captures, emojis animés,
  icônes 3D, scènes motion (compteur, courbe, verre, interdit, liste_points).
- Au moins 2 vrais plans par vidéo, vidéo réelle ou capture de site (`plans_reels_min`).
- Emojis animés : 5 animations maximum (un groupe compte pour 1).

## 4. Sources et licences

| Besoin | Source | Licence |
|---|---|---|
| Plans vidéo | Mixkit (sans clé), Pixabay (`stock_pixabay.py`, clé dans le coffre ; exclure les vidéos « ai generated ») | gratuites, sans attribution |
| Icônes 3D | Fluent Emoji 3D de Microsoft (`"icone3d"`, téléchargées et mises en cache) | MIT |
| Emojis animés | Noto Animated Emoji (Google) | CC BY 4.0 : mention dans la description |
| Photos d'objets | Wikimedia Commons (domaine public, CC0), Pixabay | vérifier ; jamais CC BY-SA |
| Sons | bibliothèque `assets/sons_reels` (earshot), posés par real-sfx | libres |

Plans en 720p : toujours en carte (`"cadre": "carte"`), jamais en plein écran vertical (flou). Montrer les plans
choisis au créateur avant le rendu.

## 5. Liste de contrôle avant d'envoyer une vidéo

1. Chaque phrase qui nomme un objet, une situation ou un refus a-t-elle sa vraie image ?
2. Le nombre de vrais plans et de scènes à icônes au trait respecte-t-il le profil ?
3. Les énumérations annoncées ont-elles leur liste qui se dévoile ?
4. La planche des évènements est-elle regardée image par image (rien de coupé, rien de vide, textes lisibles) ?
5. Les vrais sons sont-ils posés et la critique real-sfx lue (voix à 10, rien au-dessus de la voix) ?
6. Aucune répétition de lecture (téléprompteur). Whisper « lisse » les faux départs (il écrit le mot une fois et
   l'étire) : lancer `reprises.py <projet>` et traiter **chaque** zone, en particulier les « faux départ » (silence
   dans un mot étiré). Pour chaque candidat, retranscrire l'extrait seul (fenêtre de 2 à 3 s) : un mot qui revient
   ou une hésitation = coupe dans le silence, on garde la dernière prise.

## 6. Exemples tirés des vidéos du profil d'exemple

- « Évitez les tirets cadratins à répétition » : scène `interdit`, page qui défile pleine de tirets, icône interdit 3D.
- « Voici les 10 points à vérifier » : `liste_points` vide, puis un dévoilement à chaque « 1. », « 2. »..., puis la
  liste complète avec « Fais une capture d'écran ».
- « Sans nécessairement vous rendre dans les locaux » : plan d'un hall de bureau, croix bordeaux qui se dessine.
- « Si vous cherchez un emploi à distance » : plan d'une personne qui travaille sur son ordinateur chez elle.
- « Testez votre site sur mobile » : capture mobile du vrai site dans la maquette de téléphone.
