# Feuille de route de Motivy

Motivy est une boîte à outils de montage qui tourne sur le PC du créateur. L'IA du créateur (Claude Code,
Antigravity ou Grok Build) la pilote par MCP. Ce document liste les choix de départ, ce qui est en place et ce qui vient ensuite.
Les changements de chaque version sont dans le [journal des versions](../CHANGELOG.md).

## Choix de départ (décembre 2026)

| Sujet | Choix |
|---|---|
| Langage | Python pour le moteur, le serveur local et le radar ; Electron pour l'application de bureau |
| IA | L'IA de l'utilisateur pilote Motivy par MCP. Motivy ne se connecte jamais à un compte Claude, Gemini ou Grok |
| Tâches sans chat | Clé API facultative (Groq, Gemini ou Anthropic), rangée dans le coffre de Windows. Sans clé, l'alerte du matin donne les titres et les liens, sans idées |
| Publication | Pas de publication automatique : Motivy prépare la vidéo, la miniature et la description, l'utilisateur publie |
| Petites machines | Mode léger : pas de flou du décor, rendu plus rapide |
| Licence | Apache 2.0 |

## En place (version 0.5.0)

- Moteur de montage face caméra, en vertical 9:16 et en YouTube 16:9 : coupes des blancs et des reprises (même d'un
  ou deux mots), sous-titres, flou du décor, vrais plans, icônes 3D, emojis animés, scènes motion, vrais sons,
  contrôle des règles du profil avant le rendu.
- Voix : traitement « pro » pour un micro proche, « douce » pour une voix captée de loin, accélération de passages
  choisis, toujours dans les pauses.
- Profil créateur (`profil.json` et guide de plans) : couleurs claires et sombres, polices, logo, consignes, créé en
  discutant avec l'IA, dans l'application ou en ligne de commande.
- Visuels et carrousels reliés au profil, design éditorial, modèles réutilisables qu'on exporte et qu'on importe.
- Serveur MCP et skill de montage, branchés automatiquement sur Claude Code, Antigravity et Grok Build.
- Application de bureau : écran d'accueil au premier lancement, réception des vidéos du téléphone par QR code,
  suivi des montages, modèles, thèmes clair et sombre.
- Radar des créateurs suivis (RSS YouTube, yt-dlp pour les autres réseaux) avec alerte Discord.
- Windows (installateur, mise à jour en un clic) et Linux (deb, rpm, AppImage, archive portable, PC et ARM 64 bits).
- Projet d'exemple pour essayer sans filmer, README en anglais.

## Prochaines étapes

| Sujet | Détail |
|---|---|
| Prompts photo | À partir d'une photo du créateur, produire des prompts à coller dans ChatGPT ou Gemini (poses, décors, expressions pour l'avatar) |
| Tests | Intégration continue du moteur vidéo (aujourd'hui vérifié par planches d'images) |
| macOS | Installateur et chemins adaptés, à valider sur une vraie machine |
| Linux | Retours sur le paquet `.rpm` (Fedora, openSUSE) ; planification du radar avec systemd |
| Signature du code | Certificat pour éviter l'avertissement SmartScreen de Windows |
| Traduction | L'application, le profil et les guides en anglais (le README l'est déjà) |

Les idées et les demandes passent par les [issues GitHub](https://github.com/rogerfarolix/motivy-studio/issues).
