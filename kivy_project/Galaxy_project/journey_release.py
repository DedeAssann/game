"""Non-graphical release verification and isolated packaged-app smoke test."""
from pathlib import Path
import hashlib
import json
import os
import tempfile

from journey_art import BACKGROUND_FILES, BACKGROUND_DIR
from journey_sound import DURATIONS, synthesize, valid_track
from journey_music import verify_music
from journey_engine import Journey, State, SECTORS


def verify_assets():
    manifest = json.loads((BACKGROUND_DIR/"manifest.json").read_text(encoding="utf-8"))
    if set(manifest) != set(BACKGROUND_FILES.values()):
        raise RuntimeError("Artwork manifest does not match the seven sectors")
    for filename,digest in manifest.items():
        path=BACKGROUND_DIR/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise RuntimeError(f"Artwork checksum failed: {filename}")


def verify_bundle():
    verify_assets()
    verify_music()
    icon = BACKGROUND_DIR.parent/"branding"/"icon.png"
    if not icon.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("Application icon missing or invalid")
    with tempfile.TemporaryDirectory() as directory:
        for name in DURATIONS:
            path=Path(directory)/(name+".wav")
            synthesize(path,name)
            if not valid_track(path,name):
                raise RuntimeError(f"Invalid synthesized audio: {name}")
    journey=Journey(seed=3)
    journey.start()
    journey.advance(.25)
    if journey.state is not State.RUNNING or journey.score<=0:
        raise RuntimeError("Simulation check failed")


def gui_self_test():
    from kivy.clock import Clock
    from journey_ui import GalaxyJourneyApp, background_texture

    with tempfile.TemporaryDirectory() as directory:
        class VerificationApp(GalaxyJourneyApp):
            def _get_user_data_dir(self):
                return directory

        app=VerificationApp()
        failure=[]
        def check(_):
            try:
                verify_assets()
                assert app.page=="home"
                # With a dummy device, decoder/loop failure is a packaging error.
                if os.environ.get("SDL_AUDIODRIVER") == "dummy":
                    music = app.audio.tracks.get("music")
                    assert music is not None and music.loop and abs(music.length-80)<.2
                assert all(tuple(background_texture(s).size)==(1672,941) for s in SECTORS)
                app.show_sectors()
                app.choose(SECTORS[0])
                assert app.countdown.waiting
                while app.countdown.waiting:
                    app.tick(.25)
                assert app.engine.distance==0
                app.tick(1/60)
                assert app.engine.state is State.RUNNING and app.engine.distance>0
                app.pause_run()
                assert app.page=="pause"
                app.resume_run()
                assert app.page=="flight"
            except Exception as exc:
                failure.append(exc)
            finally:
                app.stop()
        Clock.schedule_once(check,.5)
        app.run()
        if failure:
            raise failure[0]
