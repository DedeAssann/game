"""Original synthesized audio (no third-party music or SFX)."""
from array import array
import math
from pathlib import Path
import wave
from kivy.core.audio import SoundLoader

RATE = 22050


def synthesize(path, duration, frequencies, loop=False):
    n = round(duration * RATE)
    samples = array("h")
    for i in range(n):
        t = i / RATE
        if loop:
            envelope = .65 + .35 * math.cos(2 * math.pi * t / duration)
        else:
            envelope = min(1., t / .025) * max(0., 1 - t / duration) ** 2
        signal = sum(math.sin(2 * math.pi * f * t) for f in frequencies) / len(frequencies)
        samples.append(int(signal * envelope * 9000))
    import sys
    if sys.byteorder == "big":
        samples.byteswap()
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())


class Audio:
    def __init__(self, directory, settings):
        self.settings = settings
        self.tracks = {}
        self.active = False
        try:
            directory = Path(directory) / "audio-v1"
            directory.mkdir(parents=True, exist_ok=True)
            for name, duration, tones in (("music", 4, (55, 82.5, 110, 165)),
                                          ("start", .25, (330, 495, 660)),
                                          ("over", .6, (75, 110, 145))):
                path = directory / (name + ".wav")
                if not path.exists():
                    synthesize(path, duration, tones, name == "music")
                sound = SoundLoader.load(str(path))
                if sound:
                    sound.loop = name == "music"
                    self.tracks[name] = sound
        except (OSError, ValueError):
            pass

    def apply(self):
        volume = self.settings["volume"]
        for name, sound in self.tracks.items():
            sound.volume = volume * (.32 if name == "music" else .85)
        music = self.tracks.get("music")
        if music:
            if self.settings["music"] and self.active:
                if music.state != "play":
                    music.play()
            else:
                music.stop()

    def effect(self, name):
        if self.settings["sfx"] and name in self.tracks:
            self.tracks[name].play()

    def playing(self, active):
        self.active = active
        self.apply()
