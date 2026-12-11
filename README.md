<div align="center">

# Motivy

Tu filmes face caméra avec ton téléphone, Motivy monte la vidéo sur ton PC.
Ton IA (Claude Code, Antigravity ou Grok Build) pilote le montage en suivant ton style.

[![Étoiles](https://img.shields.io/github/stars/rogerfarolix/motivy-studio?style=flat&label=%C3%A9toiles&color=0a0a0a)](https://github.com/rogerfarolix/motivy-studio/stargazers)
[![Licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-872323)](LICENSE)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0a0a0a)
![Python 3.12](https://img.shields.io/badge/Python-3.12-0a0a0a)
![MCP](https://img.shields.io/badge/MCP-Claude%20Code%20%7C%20Antigravity%20%7C%20Grok%20Build-f3a48e)

Site : [motivy.nealix.org](https://motivy.nealix.org) · [Journal des versions](CHANGELOG.md)

**Motivy est gratuit. S'il t'est utile, mets une étoile au dépôt (bouton ☆ Star en haut à droite) :
ça aide d'autres créateurs à le trouver.**

*English: Motivy is an open source, local-first video editing toolkit for talking-head creators, driven by your own
AI assistant through MCP. Docs are in French for now.*

<img src="docs/images/demo_app.gif" alt="L'application Motivy : premier lancement, tableau de bord, réception d'une vidéo par QR code, thème sombre" width="800">

</div>

---

## Pourquoi Motivy

Filmer une vidéo face caméra prend dix minutes. Le montage prend souvent une soirée : couper les blancs et les
reprises, sous-titrer, trouver des images, poser des sons, faire une miniature, écrire la description. Beaucoup de
vidéos restent dans le téléphone à cause de cette étape.

Motivy s'occupe de ce travail sur ton PC. Tu parles à ton IA dans Claude Code, Antigravity ou Grok Build. Elle lit ton profil,
choisit les images phrase par phrase, te montre son plan, puis demande à Motivy de faire le rendu.

| Étape | Ce que fait Motivy |
|---|---|
| Réception | un lien et un QR code sur ton Wi-Fi pour envoyer la vidéo du téléphone au PC, sans câble ni cloud |
| Coupes | retire les blancs et repère les phrases que tu as relues ou recommencées |
| Sous-titres | transcription locale (Whisper), texte placé sous le menton, à distance des bords |
| Illustrations | vrais plans vidéo, captures de sites, icônes 3D, emojis animés, scènes animées |
| Décor | flou de l'arrière-plan en local, toi et ton micro restez nets |
| Son | sons réels tirés d'une bibliothèque, mixés sous ta voix |
| Publication | miniature, description courte et hashtags. C'est toi qui publies |
| Veille | radar des créateurs que tu suis, avec une alerte Discord le matin |

## Exemple

<a href="https://motivy.nealix.org/#exemple"><img src="docs/images/exemple_miniature.jpg" alt="Miniature de la vidéo « Full remote ou worldwide ? »" width="220" align="left"></a>

« Full remote ou worldwide ? » est une prise filmée au téléphone et montée par Motivy, piloté par Claude Code. Les
blancs et les reprises sont coupés, les sous-titres sont placés sous le menton, et chaque idée a son image : vrais
plans vidéo, icônes, emojis animés et vrais sons. La miniature vient aussi de Motivy.

[Regarder la vidéo (1 min 48)](https://motivy.nealix.org/#exemple)

<sub>Vidéo de Roger Gnanih. Emojis animés : Noto Emoji (Google), CC BY 4.0.</sub>

<br clear="left">

### Les scènes animées

Une liste de 10 points qui se dévoile à chaque point annoncé, une page pleine de tirets barrée d'un interdit quand
tu dis « évitez les tirets », une checklist qui s'allume, un anneau, des barres et une courbe qui se dessinent :

![Six scènes animées de Motivy](docs/images/scenes.jpg)

## Fonctionnement

```mermaid
flowchart LR
    T[Téléphone] -- lien Wi-Fi --> M[Motivy sur ton PC]
    IA[Ton IA : Claude Code, Antigravity ou Grok Build] -- outils MCP --> M
    P[Ton profil : couleurs, règles, guide de plans] --> IA
    M --> V[Vidéo montée + miniature + description]
    R[Radar : créateurs suivis] -- alerte du matin --> D[Discord]
```

Motivy est une boîte à outils locale : coupes, son, flou, détourage, calque d'animations et rendu. Ton IA s'en sert
à travers MCP. Motivy ne se connecte jamais à ton compte Claude, Gemini ou Grok. Il te faut donc ton propre abonnement
Claude (pour Claude Code), Google (pour Antigravity) ou Grok Build.

Ton profil décrit ton style : couleurs, position des sous-titres, ce que tu veux voir à l'écran et ce que tu refuses.

## Installation (Windows 10 ou 11)

```powershell
git clone https://github.com/rogerfarolix/motivy-studio.git
cd motivy-studio
powershell -ExecutionPolicy Bypass -File installateur\installer.ps1
```

L'installateur ajoute ce qui manque (Python 3.12, ffmpeg, Node.js), crée un environnement Python isolé, installe
l'application, branche Motivy sur Claude Code, Antigravity ou Grok Build et pose un raccourci Motivy sur le bureau. Sur un PC
modeste, ajoute `-Leger` : le décor n'est pas flouté et le rendu va beaucoup plus vite.

Au premier montage, les modèles de détourage et de transcription se téléchargent (une seule fois).

## Installation sous Linux

### Une seule commande

Sous Ubuntu, Debian, Zorin, Linux Mint, Fedora et dérivés, cette commande télécharge la dernière version, vérifie le
fichier, installe l'application avec toutes ses dépendances (Python, Chromium, FFmpeg) et pose l'icône dans le menu
Applications :

```bash
curl -fsSL https://raw.githubusercontent.com/rogerfarolix/motivy-studio/main/installateur/installer-linux.sh | bash
```

L'installation prend quelques minutes, une seule fois. Ensuite, un clic sur l'icône **Motivy Studio** ouvre
l'application directement, sans rien retélécharger. Pour retirer l'application : `sudo apt remove motivy-studio` ou
`sudo dnf remove motivy-studio`.

### Paquet Debian

Sur Zorin OS 18 ou Ubuntu 24.04, télécharge le fichier `.deb` depuis la
[page des versions](https://github.com/rogerfarolix/motivy-studio/releases). Choisis `amd64` pour un PC Intel ou
AMD, ou `arm64` pour une machine ARM 64 bits. Vérifie avec `dpkg --print-architecture`.
Ouvre le fichier avec le gestionnaire de paquets ou installe-le avec APT depuis le dossier de
téléchargement en adaptant le nom du fichier.

```bash
sudo apt install ./motivy-studio_0.4.0-1_amd64.deb
```

Ouvre **Motivy Studio** dans le menu Applications. Le paquet embarque Electron et prépare Python et Chromium
pendant l'installation (réseau nécessaire à ce moment-là) : le lancement ne télécharge plus rien. Si cette étape
échoue, relance-la avec `sudo python3 /usr/lib/motivy-studio/python/preparer_linux.py --systeme`. À défaut,
Motivy prépare le moteur au premier lancement et le journal est dans
`${XDG_CACHE_HOME:-$HOME/.cache}/motivy-studio/installation.log`.
La variante autonome embarque ces dépendances et s'installe hors ligne. Le premier montage
télécharge ensuite les modèles de transcription et de détourage nécessaires.

Le paquet stocke les nouveaux projets et rendus dans `~/.motivy/studio/`. Les profils et la configuration
restent dans `~/.motivy/`. Si tu utilises déjà la version lancée depuis Git, ferme-la avant d'ouvrir le
paquet. Ses projets restent dans le dépôt où tu les as créés.

Pour mettre à jour Motivy, installe le nouveau fichier `.deb` avec APT. Pour retirer l'application,
utilise `sudo apt remove motivy-studio`. Les fichiers utilisateur restent sur le disque.

Pour fabriquer les paquets depuis le dépôt, installe Git, Node.js avec npm, FFmpeg, curl, unzip, binutils
et dpkg-dev, puis lance les commandes suivantes. Les fichiers sortent dans `dist/`.

```bash
bash installateur/fabriquer-deb.sh amd64
bash installateur/fabriquer-deb.sh arm64
```

Pour fabriquer la variante autonome, fournis les roues Python 3.12 de l’architecture cible avec
`MOTIVY_WHEELHOUSE` et le dossier des navigateurs du même Playwright avec `MOTIVY_CHROMIUM_CACHE`.

### AppImage (toute distribution)

Télécharge `Motivy_Studio-<version>-x86_64.AppImage` (ou `aarch64`) depuis la page des versions, puis :

```bash
chmod +x Motivy_Studio-*.AppImage
./Motivy_Studio-*.AppImage
```

Elle prépare son moteur au premier lancement seulement (une fois, réseau nécessaire). Elle demande Python 3.12 ou plus récent avec `venv` (`python3-venv` sous Debian et Ubuntu) et FFmpeg, comme le
paquet `.deb`. Sous Ubuntu 24.04, installe `libfuse2t64` si l'AppImage refuse de démarrer, ou lance-la avec
`--appimage-extract-and-run`. Pour l'ajouter au menu Applications avec son icône, utilise
[AppImageLauncher](https://github.com/TheAssassin/AppImageLauncher) ou Gear Lever. Le bac à sable de Chromium est
désactivé dans l'AppImage ; préfère le `.deb` ou le `.rpm` si tu peux.

### Paquet RPM (Fedora, openSUSE)

```bash
sudo dnf install ./motivy-studio-0.4.0-1.x86_64.rpm
```

FFmpeg doit être installé (sous Fedora, activer [RPM Fusion](https://rpmfusion.org) puis `sudo dnf install ffmpeg`).
Retrait : `sudo dnf remove motivy-studio`.

### Archive portable

Pour une installation sans droits root dans `~/.local`, décompresse `motivy-studio-<version>-linux-<arch>.tar.gz`,
entre dans le dossier et lance `./installer.sh` (`./installer.sh --retirer` pour désinstaller).

Pour fabriquer ces formats : `bash installateur/fabriquer-rpm.sh`, `fabriquer-appimage.sh` ou
`fabriquer-archive.sh` (même usage que `fabriquer-deb.sh`). Le RPM demande `rpmbuild`, l'AppImage télécharge
`appimagetool` et demande `desktop-file-utils`.

### Depuis le dépôt Git

Depuis une session graphique, installe Node.js 22 ou plus récent avec npm. Sur Zorin OS 18 ou
Ubuntu 24.04, utilise les commandes suivantes pour installer Python avec `venv`, FFmpeg, Git
et les bibliothèques graphiques d’Electron. Sur une autre distribution, utilise les paquets
équivalents et Python 3.11 ou plus récent.

```bash
sudo apt update
sudo apt install git ca-certificates python3 python3-venv ffmpeg libgtk-3-0t64 libnss3 libgbm1 libasound2t64
git clone https://github.com/rogerfarolix/motivy-studio.git
cd motivy-studio
bash installateur/installer.sh
```

L’installateur prépare `python/venv`, installe Chromium pour Playwright et installe Electron dans
`desktop/node_modules`. Ouvre ensuite **Motivy Studio** dans le menu Applications ou lance
`npm --prefix desktop start` depuis le dépôt. Passe `--sans-raccourci` à l’installateur si tu souhaites
utiliser uniquement la commande. Si Playwright signale des bibliothèques système manquantes,
installe-les avec `python/venv/bin/python -m playwright install-deps chromium`.
Si Electron signale une erreur de sandbox sur Ubuntu 24.04, utilise le paquet Debian,
qui installe le binaire de sandbox avec les permissions requises. Ubuntu restreint la
création d’espaces de noms utilisateur par AppArmor.
[Notes de version d’Ubuntu 24.04](https://discourse.ubuntu.com/t/ubuntu-24-04-lts-noble-numbat-release-notes/39890)

Pour développer depuis Git dans ce cas, tu peux lancer le dépôt avec l’Electron installé par le
paquet de la même version.

```bash
ELECTRON_OVERRIDE_DIST_PATH=/usr/lib/motivy-studio/electron npm --prefix desktop start
```

Pour vérifier le moteur après l’installation, lance les tests depuis la racine du dépôt.

```bash
MOTIVY_HOME="$(mktemp -d)" python/venv/bin/python -m unittest discover -s python/tests -v
```

Pour brancher Claude Code ou Antigravity, exécute cette commande depuis la racine du dépôt.

```bash
PYTHONPATH=python python/venv/bin/python -m motivy_local.brancher_ia
```

Whisper télécharge son modèle au premier montage. Pour utiliser un modèle multilingue plus petit
ou un modèle CTranslate2 déjà téléchargé, lance Motivy avec `MOTIVY_WHISPER_MODEL=base npm --prefix desktop start`
ou indique le chemin absolu du dossier du modèle à la place de `base`.
Le mode léger utilise une position fixe par défaut pour les sous-titres et désactive le flou du décor.

## Premiers pas

1. Ouvre Motivy. L'écran d'accueil te demande ton nom, ton style et le dossier où arrivent les vidéos, puis vérifie
   que ton IA est branchée.
2. Crée ton profil : dans Claude Code, Antigravity ou Grok Build, dis « crée mon profil Motivy ». L'IA te pose une dizaine de
   questions, ou analyse 2 ou 3 vidéos que tu aimes. En ligne de commande : `python -m motivy_local.profils creer`.
3. Tourne ta vidéo : vertical, une seule prise, avec ton téléprompteur.
4. Envoie-la : bouton « Depuis le téléphone » dans l'onglet Montage vidéo, puis scanne le QR code.
5. Demande à ton IA : « monte la vidéo que je viens d'envoyer, voici mon script ». Elle te montre quelles images
   elle prévoit et à quel moment, avant de lancer le rendu.
6. Récupère la vidéo, la miniature et la description, puis publie.

Le guide [Ton premier montage](docs/PREMIER_MONTAGE.md) reprend ces étapes avec des captures.

## Le profil créateur

Un profil est un dossier `profils/<nom>/` ou `~/.motivy/profils/<nom>/` :

| Fichier | Rôle |
|---|---|
| `profil.json` | couleurs, style des sous-titres, règles (oblique, zoom, emojis, durée des scènes, nombre de vrais plans) |
| `guide.md` | ton guide de plans, que l'IA lit avant chaque montage |
| `avatar/` | facultatif : ton avatar animé (closed, ah, oh, ee, shock en PNG) |

Si le montage proposé enfreint une règle du profil, le moteur refuse le rendu et dit pourquoi. Le dossier
[`profils/roger`](profils/roger) montre un profil complet avec des règles strictes.

## Le radar

```powershell
python -m motivy_local.radar ajouter "Nom" youtube https://www.youtube.com/@chaine
python -m motivy_local.radar scanner
python -m motivy_local.radar planifier 08:00
```

YouTube passe par son flux RSS officiel. TikTok, Instagram et X passent par yt-dlp, qui ne lit que les informations
publiques. Le radar donne des idées de sujets et n'enregistre pas le contenu des autres créateurs.

Le webhook Discord et la clé API facultative (Groq, Anthropic ou Gemini, pour recevoir des idées) se saisissent dans
l'application, qui les range dans le coffre du système. Sous Linux, un service Secret Service actif
dans la session graphique (par exemple GNOME Keyring) permet à Motivy d'enregistrer ces clés. En ligne de commande :

```powershell
python -c "import keyring,getpass; keyring.set_password('motivy','discord_webhook',getpass.getpass())"
```

## Mises à jour

Le numéro de version est affiché dans l'application, en bas de la barre latérale. Au démarrage, Motivy regarde si
une nouvelle version est sortie sur GitHub (au plus une fois toutes les 6 heures) et affiche alors les nouveautés.
Sous Windows, utilise le bouton « Mettre à jour » ou lance ce script :

```powershell
powershell -ExecutionPolicy Bypass -File installateur\mettre_a_jour.ps1
```

Le script récupère la dernière version et réinstalle seulement les dépendances qui ont changé. Tes profils, ta
configuration, tes clés et tes vidéos restent en place. Le [journal des versions](CHANGELOG.md) liste les
changements de chaque version.

Sous Linux, ferme Motivy et mets le dépôt à jour depuis le terminal.

```bash
git pull --ff-only
bash installateur/installer.sh
npm --prefix desktop start
```

## Désinstallation sous Windows

```powershell
powershell -ExecutionPolicy Bypass -File installateur\desinstaller.ps1        # garde profils et configuration
powershell -ExecutionPolicy Bypass -File installateur\desinstaller.ps1 -Tout  # supprime aussi profils, config et clés
```

Le script débranche Motivy de ton IA et supprime le raccourci, l'environnement Python et la tâche planifiée du radar.
Tes vidéos ne sont jamais supprimées.

## Documentation

- [Ton premier montage](docs/PREMIER_MONTAGE.md) : de l'installation à la vidéo publiée.
- [Guide de réflexion](publisher/videos/GUIDE_REFLEXION.md) : comment choisir l'animation qui va avec chaque phrase.
- [Guide du moteur](publisher/videos/GUIDE_MONTAGE_AGENT.md) : tous les types d'évènements et leurs options.
- [Audit](docs/AUDIT.md) : sécurité, licences, limites connues.
- [Feuille de route](docs/PLAN_OPEN_SOURCE.md) : ce qui est en place et ce qui vient ensuite.
- [Sécurité](SECURITY.md) : signaler une faille.

## Limites connues

- Sous Linux, tu peux lancer le radar à la demande avec
  `PYTHONPATH=python python/venv/bin/python -m motivy_local.radar scanner`. La commande `planifier`
  utilise le planificateur Windows.
- macOS reste à valider.
- Motivy est pensé pour la vidéo verticale face caméra (TikTok, Reels, Shorts).
- Le rendu demande une machine correcte : compte 30 minutes à 1 heure pour 3 minutes de vidéo avec le flou du décor.
  Sur un petit PC, le mode léger est conseillé.

## Licences

Le code est sous licence [Apache 2.0](LICENSE). Les polices, icônes et emojis ont leur propre licence, listée dans
[NOTICE](NOTICE). Les emojis animés Noto demandent la mention « Emojis animés : Noto Emoji (Google), CC BY 4.0 » dans
la description de la vidéo.

## Contribuer

Les retours et les contributions sont bienvenus. Pour une grosse modification, ouvre d'abord une issue pour en
discuter. Les détails sont dans [CONTRIBUTING.md](CONTRIBUTING.md).

<div align="center">

Fait au Bénin par [Roger Gnanih](https://roger.nealix.org), après un Grok Bot Day entre amis.

</div>
