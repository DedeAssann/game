"""Packaged original soundtrack and offline integrity check."""
from pathlib import Path
import hashlib
import json

MUSIC_DIR = Path(__file__).resolve().parent / "assets" / "music"
MUSIC_PATH = MUSIC_DIR / "beyond-the-horizon.ogg"


def verify_music():
    manifest = json.loads((MUSIC_DIR/"manifest.json").read_text(encoding="utf-8"))
    data = MUSIC_PATH.read_bytes()
    if not data.startswith(b"OggS") or hashlib.sha256(data).hexdigest() != manifest["sha256"]:
        raise RuntimeError("Original soundtrack missing or damaged")
    if manifest["duration"] != 80.0 or manifest["channels"] != 2 or manifest["sample_rate"] != 44100:
        raise RuntimeError("Soundtrack metadata mismatch")
    return MUSIC_PATH
