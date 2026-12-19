"""Run an actual Kivy session through all screens, with optional screenshots.

Linux headless: SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy python tests/smoke_gui.py
"""
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import GalaxyJourneyApp
from kivy.clock import Clock
from kivy.core.window import Window
from journey_engine import State, SECTORS
from journey_ui import background_texture


def run():
    with tempfile.TemporaryDirectory() as temporary:
        class SmokeApp(GalaxyJourneyApp):
            def _get_user_data_dir(self):
                return temporary

        app = SmokeApp()
        screenshots = os.environ.get("GALAXY_SCREENSHOTS")
        if screenshots:
            Path(screenshots).mkdir(parents=True, exist_ok=True)

        def capture(name):
            if screenshots:
                Window.screenshot(name=str(Path(screenshots) / (name + ".png")))

        def go_home():
            assert app.page == "home"
            for sector in SECTORS:
                texture = background_texture(sector)
                assert texture is not None and tuple(texture.size) == (1672, 941)
            app.show_home()

        def home():
            capture("home")
            app.show_settings()

        def settings():
            capture("settings")
            app.set_difficulty("Expert")
            app.toggle("sfx")
            app.volume(None, .25)
            app.show_home()
            app.show_sectors()

        def sectors():
            capture("sectors")
            app.choose(SECTORS[4])
            assert app.page == "flight"

        def flight():
            capture("flight")
            x = app.engine.x
            app.key_down(None, 276)
            app.tick(1/60)
            app.key_up(None, 276)
            assert app.engine.x < x
            app.pause_run()
            assert app.engine.state is State.PAUSED

        def pause():
            capture("pause")
            distance = app.engine.distance
            app.tick(.2)
            assert app.engine.distance == distance
            app.resume_run()
            for _ in range(60):
                app.engine.advance(1/120, 1)
            app.tick(1/60)
            assert app.page == "over"

        def over():
            capture("over")
            assert app.save_data.best("White Dwarf", "Expert") > 0
            app.start_run()
            assert app.engine.score == 0
            app.pause_run()
            app.show_sectors()
            Window.size = (760,490)

        def finish():
            capture("sectors-small")
            assert app.page == "sectors"
            app.set_difficulty("Beginner")
            app.show_sectors()
            Window.size = (1200,720)
            app.choose(SECTORS[1])

        def beginner():
            assert app.page == "flight"
            assert app.engine.difficulty == "Beginner"
            assert all(len(row.columns) == 1 + abs(row.exit-row.entry)
                       for row in app.engine.visible_rows())
            capture("beginner-flight")
            print("GUI smoke passed", flush=True)

        actions = iter((go_home, home, settings, sectors, flight, pause, over, finish, beginner))
        failure = []

        def step(_dt):
            try:
                next(actions)()
                Clock.schedule_once(step, .25)
            except StopIteration:
                app.stop()
            except Exception as exc:
                failure.append(exc)
                app.stop()

        Clock.schedule_once(step, .5)
        app.run()
        if failure:
            raise failure[0]


if __name__ == "__main__":
    run()
