# Contribuer à Motivy

Merci de vouloir améliorer Motivy. Pour une grosse modification, ouvre d'abord une issue pour en discuter.

## Avant d'envoyer une pull request

- Sous Linux, installe les dépendances depuis le dépôt puis lance
  `python/venv/bin/python -m unittest discover -s python/tests -v` depuis la racine.
  [Installation sous Linux](README.md#installation-sous-linux)
- Sous Windows, avec les dépendances installées, lance `py -m unittest discover -s python/tests -v` depuis la racine.
- Ajoute une ligne dans la section « Non publié » du [journal des versions](CHANGELOG.md) si le changement se voit
  pour l'utilisateur (crée la section si elle n'existe pas).
- Ne mets aucune donnée personnelle ni aucune clé dans le code ou les exemples. Les secrets passent par `keyring`.
- N'ajoute que des ressources sous licence libre (CC0, domaine public, MIT, OFL, Apache) et note leur source.

## Moteur vidéo

- Un nouveau type d'animation se teste avec une planche d'images (exemples dans `docs/images`) et s'ajoute au
  [guide de réflexion](publisher/videos/GUIDE_REFLEXION.md).
- Le calque `parole_overlay.html` a un noyau verrouillé par empreinte. Après une modification, régénère
  `parole_overlay.noyau.html` et `parole_overlay.noyau.sha256` (voir `controle_regles.py`).

## Textes

Français simple, phrases courtes, tutoiement. Pas d'emojis ni de tirets cadratins dans la documentation.

## Publier une version (mainteneurs)

1. Renomme la section « Non publié » du journal des versions en `## [X.Y.Z] - AAAA-MM-JJ` et ajoute le lien de
   comparaison en bas du fichier.
2. Fais un commit, puis lance `python scripts/nouvelle_version.py X.Y.Z`. Le script vérifie les tests, met à jour
   `VERSION` et `desktop/package.json`, crée le tag et pousse.
3. GitHub crée la release avec les notes du journal et les paquets Linux `amd64` et `arm64`.
   Les applications installées la proposent au démarrage.
