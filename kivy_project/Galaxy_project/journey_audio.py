"""Continuous original soundtrack plus independently controlled flight effects."""
import logging
from pathlib import Path
from journey_sound import DURATIONS, LOOPS, synthesize, valid_track
from journey_music import verify_music

LOGGER = logging.getLogger(__name__)


class Audio:
    def __init__(self, directory, settings, loader=None):
        self.settings = settings
        self.tracks = {}
        self.active = False
        self.intensity = 0.
        if loader is None:
            from kivy.core.audio import SoundLoader
            loader = SoundLoader.load
        # Music is a bundled stereo track, not a short synthesized cache loop.
        try:
            music = loader(str(verify_music()))
            if music:
                music.loop = True
                self.tracks["music"] = music
            else:
                LOGGER.warning("Soundtrack decoder unavailable")
        except (OSError,ValueError,RuntimeError) as exc:
            LOGGER.warning("Soundtrack unavailable: %s",exc)
        directory = Path(directory) / "audio-v2"
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            LOGGER.warning("Audio cache unavailable: %s",exc)
            self.apply()
            return
        for name in DURATIONS:
            try:
                path = directory / (name + ".wav")
                if not valid_track(path,name):
                    synthesize(path,name)
                sound = loader(str(path))
                if sound:
                    sound.loop = name in LOOPS
                    self.tracks[name] = sound
            except (OSError, ValueError, RuntimeError) as exc:
                LOGGER.warning("Audio track %s unavailable: %s",name,exc)
        self.apply()

    def _loop(self, name, enabled):
        sound = self.tracks.get(name)
        if sound:
            if enabled and sound.state != "play":
                sound.play()
            elif not enabled and sound.state == "play":
                sound.stop()

    def set_intensity(self, intensity):
        self.intensity = max(0.,min(1.,intensity))
        engine = self.tracks.get("engine")
        if engine:
            engine.volume = self.settings["volume"]*(.12+.25*self.intensity)

    def apply(self):
        volume = self.settings["volume"]
        for name, sound in self.tracks.items():
            if name == "engine":
                continue
            sound.volume = volume * (.83 if name == "music" else .70)
            if name not in LOOPS and not self.settings["sfx"]:
                sound.stop()
        self.set_intensity(self.intensity)
        self._loop("music", self.settings["music"])
        self._loop("engine", self.settings["sfx"] and self.active)

    def effect(self, name):
        if self.settings["sfx"] and name not in LOOPS and name in self.tracks:
            if name == "stage" and "turn" in self.tracks:
                self.tracks["turn"].stop()
            sound = self.tracks[name]
            if sound.state == "play":
                sound.stop()
            sound.play()

    def playing(self, active):
        self.active = active
        self.apply()
        for name in (("over","record") if active else tuple(n for n in DURATIONS if n not in LOOPS)):
            if name in self.tracks:
                self.tracks[name].stop()

    def stop(self):
        self.active = False
        for sound in self.tracks.values():
            sound.stop()
