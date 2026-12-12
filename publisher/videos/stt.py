"""Transcription locale (faster-whisper, modèle large-v3-turbo, processeur), au même format que l'API Groq :
{'text': ..., 'words': [{'word', 'start', 'end'}]}. Utilisée quand Groq est indisponible (clé refusée le 22/11/2026)
ou quand le projet demande "transcription": "local". Le modèle (~1,6 Go) est téléchargé au premier appel."""
import os
import sys
from functools import lru_cache


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    modele = os.environ.get('MOTIVY_WHISPER_MODEL') or 'large-v3-turbo'
    print(f'Chargement de Whisper ({modele}). Le premier téléchargement peut prendre du temps.',
          file=sys.stderr, flush=True)
    return WhisperModel(modele, device='cpu', compute_type='int8')


def _audio(chemin):
    """Décodage par ffmpeg (évite PyAV, dont la version installée n'est pas compatible) : mono 16 kHz, float32."""
    import subprocess
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(chemin), '-f', 's16le', '-ac', '1', '-ar', '16000', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def transcrire(chemin, prompt='', mots=True):
    segs, _ = _model().transcribe(_audio(chemin), language='fr', initial_prompt=prompt or None, word_timestamps=mots,
                                  vad_filter=False, beam_size=5, temperature=0)
    words, texte = [], []
    for s in segs:
        texte.append(s.text.strip())
        for w in (s.words or []):
            words.append(dict(word=w.word, start=round(w.start, 3), end=round(w.end, 3)))
    return dict(text=' '.join(texte), words=words)


def cle_groq():
    """Clé Groq (transcription rapide) : variable GROQ_API_KEY, sinon coffre du système (keyring, « motivy »/« groq »).
    Sans clé : None, et la transcription se fait en local (faster-whisper)."""
    import os
    k = os.environ.get('GROQ_API_KEY')
    if not k:
        try:
            import keyring
            k = keyring.get_password('motivy', 'groq')
        except Exception:
            k = None
    return k or None
