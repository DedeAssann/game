"""Atomic settings and versioned local scoreboards; old scores are retained."""
from dataclasses import asdict
import json
import os
from pathlib import Path
import tempfile

from journey_score import RunResult, SCORE_VERSION, TOP_COUNT
from journey_profile import clean_profile, add_run

DEFAULTS = {"difficulty": "Intermediate", "music": True, "sfx": True,
            "volume": 0.55, "fullscreen": False, "reduced_effects": False}


def _parse_result(raw):
    if not isinstance(raw, dict):
        return None
    values = [raw.get(key) for key in ("distance_points", "turns", "duration_ms")]
    if not all(type(value) is int and value >= 0 for value in values):
        return None
    result = RunResult(*values)
    return result if result.score > 0 else None


class SaveData:
    def __init__(self, path):
        self.path = Path(path)
        # Keep the old distance-only records under their original key.
        self.data = {**DEFAULTS, "records": {}, "leaderboards": {SCORE_VERSION: {}}, "profile": clean_profile(None)}
        self.error = None
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return
            if raw.get("difficulty") in ("Beginner", "Intermediate", "Advanced", "Expert"):
                self.data["difficulty"] = raw["difficulty"]
            for key in ("music", "sfx", "fullscreen", "reduced_effects"):
                if isinstance(raw.get(key), bool):
                    self.data[key] = raw[key]
            volume = raw.get("volume")
            if type(volume) in (float, int) and 0 <= volume <= 1:
                self.data["volume"] = volume
            self.data["profile"] = clean_profile(raw.get("profile"))
            records = raw.get("records")
            if isinstance(records, dict):
                self.data["records"] = {key: value for key, value in records.items()
                                        if isinstance(key, str) and type(value) is int and value >= 0}
            boards = raw.get("leaderboards")
            if isinstance(boards, dict):
                # Preserve other scoring seasons, but never mix their results.
                self.data["leaderboards"].update(boards)
                original = boards.get(SCORE_VERSION)
                current = {}
                if isinstance(original, dict):
                    for key, entries in original.items():
                        if isinstance(entries, list):
                            parsed = [result for entry in entries if (result := _parse_result(entry))]
                            parsed.sort(key=lambda result: result.score, reverse=True)
                            current[key] = [asdict(result) for result in parsed[:TOP_COUNT]]
                self.data["leaderboards"][SCORE_VERSION] = current
        except FileNotFoundError:
            pass
        except (OSError, ValueError, UnicodeError) as exc:
            self.error = str(exc)

    @property
    def _board(self):
        return self.data["leaderboards"][SCORE_VERSION]

    def leaderboard(self, sector, difficulty):
        return tuple(RunResult(**entry) for entry in self._board.get(f"{sector}|{difficulty}", ()))

    def legacy_best(self, sector, difficulty):
        return self.data["records"].get(f"{sector}|{difficulty}", 0)

    def best(self, sector, difficulty):
        entries = self.leaderboard(sector, difficulty)
        return entries[0].score if entries else 0

    def record_run(self, sector, difficulty, result):
        """Store top five positive scores. Return True only for a strict new best."""
        if _parse_result(asdict(result)) is None:
            return False
        key = f"{sector}|{difficulty}"
        previous = self.leaderboard(sector, difficulty)
        new_best = result.score > self.best(sector, difficulty)
        entries = sorted((*previous, result), key=lambda item: item.score, reverse=True)[:TOP_COUNT]
        if tuple(entries) != previous:
            self._board[key] = [asdict(item) for item in entries]
        # Every positive completed run contributes, even when it misses the top five.
        add_run(self.data["profile"], result)
        self.save()
        return new_best

    def reset_current_records(self):
        self._board.clear()
        return self.save()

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
