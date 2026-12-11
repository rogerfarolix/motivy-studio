"""Objets 3D pour les carrousels et visuels : icônes Fluent Emoji 3D de Microsoft (licence MIT), PNG transparents.

`objet(nom)` télécharge l'icône une fois (github.com/microsoft/fluentui-emoji, dossier assets) puis la garde en cache.
Noms en anglais : « light bulb », « rocket », « laptop », « brain », « globe showing europe-africa », « trophy »...
Hors ligne ou nom inconnu : renvoie None (le gabarit se passe alors de l'objet).
"""
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'publisher' / 'videos'))
import profil as _p  # noqa: E402

# Suggestions classées par thème (nom exact du dépôt Fluent)
SUGGESTIONS = {
    'idee': ['light bulb', 'brain', 'sparkles', 'puzzle piece', 'crystal ball'],
    'tech': ['laptop', 'mobile phone', 'gear', 'robot', 'locked', 'shield'],
    'croissance': ['rocket', 'chart increasing', 'trophy', 'target', 'gem stone'],
    'communication': ['speech balloon', 'megaphone', 'envelope', 'handshake', 'globe showing europe-africa'],
    'creation': ['artist palette', 'camera', 'movie camera', 'microphone', 'memo'],
    'personnes': ['bust in silhouette', 'smiling face', 'thumbs up', 'waving hand'],
}


def objet(nom):
    """Chemin du PNG de l'icône 3D (mis en cache), ou None."""
    n = ' '.join(str(nom or '').strip().lower().replace('_', ' ').split())
    if not n:
        return None
    f = _p.asset('icones3d', f"{n.replace(' ', '_')}.png")
    if f.exists():
        return f
    dossier = urllib.parse.quote(n[:1].upper() + n[1:])
    url = f"https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets/{dossier}/3D/{n.replace(' ', '_')}_3d.png"
    try:
        data = urllib.request.urlopen(url, timeout=30).read()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        return f
    except Exception:
        return None
