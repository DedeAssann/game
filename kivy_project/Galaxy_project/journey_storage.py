"""Small, resilient, atomic user save; no personal information collected."""
import json
import os
from pathlib import Path
import tempfile

DEFAULTS = {"difficulty": "Intermediate", "music": True, "sfx": True,
            "volume": 0.55, "fullscreen": False, "records": {}}


class SaveData:
    def __init__(self, path):
        self.path = Path(path)
        self.data = {**DEFAULTS, "records": {}}
        self.error = None
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return
            if raw.get("difficulty") in ("Beginner", "Intermediate", "Advanced", "Expert"):
                self.data["difficulty"] = raw["difficulty"]
            for key in ("music", "sfx", "fullscreen"):
                if isinstance(raw.get(key), bool):
                    self.data[key] = raw[key]
            volume = raw.get("volume")
            if type(volume) in (float, int) and 0 <= volume <= 1:
                self.data["volume"] = volume
            records = raw.get("records")
            if isinstance(records, dict):
                self.data["records"] = {key: value for key, value in records.items()
                                        if isinstance(key, str) and type(value) is int and value >= 0}
        except FileNotFoundError:
            pass
        except (OSError, ValueError, UnicodeError) as exc:
            self.error = str(exc)

    def best(self, sector, difficulty):
        return self.data["records"].get(f"{sector}|{difficulty}", 0)

    def record(self, sector, difficulty, score):
        key = f"{sector}|{difficulty}"
        if score > self.best(sector, difficulty):
            self.data["records"][key] = int(score)
            self.save()
            return True
        return False

    def save(self):
        name = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                             delete=False) as handle:
                name = handle.name
                json.dump(self.data, handle, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(name, self.path)
            self.error = None
            return True
        except OSError as exc:
            self.error = str(exc)
            return False
        finally:
            if name and os.path.exists(name):
                try:
                    os.unlink(name)
                except OSError:
                    pass
