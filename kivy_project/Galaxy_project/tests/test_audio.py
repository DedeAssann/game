from array import array
from pathlib import Path
import tempfile
import unittest
import wave

from journey_audio import Audio
from journey_sound import DURATIONS, LOOPS, RATE, sample, synthesize, valid_track
from journey_music import verify_music


class FakeSound:
    def __init__(self):
        self.state="stop"
        self.loop=False
        self.volume=0
        self.plays=0
    def play(self):
        self.state="play"
        self.plays+=1
    def stop(self):
        self.state="stop"


class AudioTests(unittest.TestCase):
    def test_wave_files_and_loop_seams(self):
        with tempfile.TemporaryDirectory() as d:
            for name,duration in DURATIONS.items():
                with self.subTest(name=name):
                    path=Path(d)/(name+".wav")
                    synthesize(path,name)
                    self.assertTrue(valid_track(path,name))
                    with wave.open(str(path),"rb") as file:
                        pcm=array("h",file.readframes(file.getnframes()))
                    self.assertEqual(len(pcm),round(duration*RATE))
                    self.assertGreater(max(abs(i) for i in pcm),100)
                    self.assertLess(max(abs(i) for i in pcm),26000)
                    self.assertLess(abs(pcm[-1]-pcm[0]),2000)
                    if name in LOOPS:
                        self.assertAlmostEqual(sample(name,0.),sample(name,duration),places=7)

    def test_audio_lifecycle_cache_repair_and_mute(self):
        with tempfile.TemporaryDirectory() as d:
            directory=Path(d)/"audio-v2"
            directory.mkdir()
            (directory/"turn.wav").write_bytes(b"bad")
            settings={"volume":.55,"music":True,"sfx":True}
            audio=Audio(d,settings,loader=lambda _:FakeSound())
            self.assertEqual(set(audio.tracks),set(DURATIONS)|{"music"})
            self.assertTrue(valid_track(directory/"turn.wav","turn"))
            self.assertTrue(audio.tracks["music"].loop)
            self.assertTrue(audio.tracks["engine"].loop)
            self.assertEqual(audio.tracks["music"].state,"play")
            self.assertEqual(audio.tracks["music"].plays,1)
            audio.playing(True)
            self.assertEqual(audio.tracks["music"].state,"play")
            self.assertEqual(audio.tracks["music"].plays,1)
            self.assertEqual(audio.tracks["engine"].state,"play")
            before=audio.tracks["engine"].volume
            audio.set_intensity(1)
            self.assertGreater(audio.tracks["engine"].volume,before)
            audio.effect("turn")
            self.assertEqual(audio.tracks["turn"].plays,1)
            audio.effect("stage")
            self.assertEqual(audio.tracks["turn"].state,"stop")
            settings["sfx"]=False
            audio.apply()
            self.assertEqual(audio.tracks["engine"].state,"stop")
            self.assertEqual(audio.tracks["stage"].state,"stop")
            audio.effect("turn")
            self.assertEqual(audio.tracks["turn"].plays,1)
            self.assertEqual(audio.tracks["music"].state,"play")
            audio.playing(False)
            self.assertEqual(audio.tracks["music"].state,"play")
            self.assertEqual(audio.tracks["music"].plays,1)
            settings["music"]=False
            audio.apply()
            self.assertEqual(audio.tracks["music"].state,"stop")
            settings["music"]=True
            audio.apply()
            self.assertEqual(audio.tracks["music"].plays,2)
            audio.stop()
            self.assertTrue(all(s.state=="stop" for s in audio.tracks.values()))

    def test_bundled_soundtrack_integrity(self):
        self.assertTrue(verify_music().is_file())

    def test_unavailable_loader_is_nonfatal(self):
        with tempfile.TemporaryDirectory() as d:
            def failed(_):
                raise RuntimeError("no device")
            audio=Audio(d,{"volume":.55,"music":True,"sfx":True},loader=failed)
            self.assertFalse(audio.tracks)
            audio.playing(True)
            audio.effect("turn")
            audio.stop()
