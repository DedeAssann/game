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
from kivy.animation import Animation
from kivy.core.window import Window
from journey_engine import State, SECTORS, STEP
from journey_ui import background_texture
from journey_score import RunResult
from journey_effects import CRASH_DURATION
from journey_storage import SaveData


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

        def finish_countdown():
            distance,score = app.engine.distance,app.engine.score
            assert app.countdown.waiting
            while app.countdown.waiting:
                app.tick(.25)
            assert app.engine.distance == distance and app.engine.score == score
            assert app.countdown.text == "GO"

        def go_home():
            assert app.page == "home"
            if os.environ.get("SDL_AUDIODRIVER") == "dummy":
                music = app.audio.tracks["music"]
                assert music.loop and music.state=="play" and abs(music.length-80)<.2
            for sector in SECTORS:
                texture = background_texture(sector)
                assert texture is not None and tuple(texture.size) == (1672, 941)
            app.show_home()

        def home():
            capture("home")
            app.show_profile()
            assert app.page == "profile"

        def profile_empty():
            capture("profile-empty")
            app.show_home()
            app.show_records()
            assert app.page == "records"

        def records_empty():
            capture("records-empty")
            app.leave_records()
            assert app.page == "home"
            app.show_settings()

        def settings():
            capture("settings")
            app.reset_popup = app.confirm_reset()

        def reset_dialog():
            capture("reset-dialog")
            app.reset_popup.dismiss(animation=False)
            assert app.reset_popup.parent is None
            app.set_difficulty("Expert")
            app.toggle("sfx")
            assert not app.settings["sfx"]
            app.toggle("sfx")
            assert app.settings["sfx"]
            app.toggle("reduced_effects")
            assert app.view.reduced_effects
            app.toggle("reduced_effects")
            assert not app.view.reduced_effects
            app.volume(None, .25)
            app.show_home()
            app.show_sectors()

        def verify_sector_previews():
            previews=[w.sector_preview for w in app.overlay.walk()
                      if getattr(w,"sector_preview",None) is not None]
            assert len(previews)==7
            for art in previews:
                assert art.size[0]>0 and art.size[1]>0
                assert abs(art.size[0]/art.size[1]-1672/941)<1e-5
                assert tuple(art.tex_coords)==tuple(art.texture.tex_coords)

        def sectors():
            verify_sector_previews()
            capture("sectors")
            app.choose(SECTORS[4])
            assert app.page == "flight"
            assert app.hud["stage"].text == "1/5"

        def countdown():
            capture("countdown")
            assert app.engine.distance == 0
            finish_countdown()

        def after_launch():
            for _ in range(3):
                app.tick(.25)
            assert not app.countdown.text

        def flight():
            capture("flight")
            x = app.engine.x
            app.key_down(None, 276)
            app.tick(1/60)
            app.key_up(None, 276)
            assert app.engine.x < x
            assert app.hud["best"].text == app.hud["score"].text
            assert app.hud["best_title"].text == "NEW BEST"
            app.pause_run()
            assert app.engine.state is State.PAUSED
            if os.environ.get("SDL_AUDIODRIVER") == "dummy":
                assert app.audio.tracks["music"].state=="play"

        def pause():
            capture("pause")
            distance = app.engine.distance
            app.tick(.2)
            assert app.engine.distance == distance
            app.resume_run()
            finish_countdown()
            # Simulate the real route through stage two without waiting in real time.
            turns=app.engine.result.turns
            for _ in range(4000):
                e=app.engine
                target=e.path_x(e.distance+e.speed*.09)
                e.advance(STEP,max(-1,min(1,12*(target-e.x)/e.lateral_limit)))
                assert e.state is State.RUNNING
                if e.result.turns>turns:
                    app.tick(STEP)
                    break
            assert app.view.effects.turn_delta>0
            assert app.turn_notice.opacity>0

        def turn():
            capture("turn-reward")
            for _ in range(4000):
                e=app.engine
                target=e.path_x(e.distance+e.speed*.09)
                e.advance(STEP,max(-1,min(1,12*(target-e.x)/e.lateral_limit)))
                assert e.state is State.RUNNING
                if e.stage>=2:
                    app.tick(STEP)
                    break
                app.view.effects.observe(e.stage,e.result.turns,e.elapsed)
            assert app.hud["stage"].text=="2/5"
            assert app.stage_notice.opacity>0

        def stage():
            capture("stage")
            # Deliberately leave the corridor to exercise real collision handling.
            for _ in range(120):
                app.engine.advance(STEP,1)
                if app.engine.state is State.OVER:
                    break
            app.tick(STEP)
            assert app.page=="over"
            assert app.view.effects.crash_age==0
            assert app.over_card.opacity==0

        def crash():
            assert 0<app.view.effects.crash_age<=CRASH_DURATION
            app.tick(.1)
            app.tick(.1)

        def crash_visible():
            capture("collision")
            for _ in range(10):
                app.tick(.1)
            assert app.view.effects.crash_age==CRASH_DURATION
            assert app.over_card.opacity==1 and not app.over_card.disabled

        def over():
            capture("over")
            assert app.save_data.best("White Dwarf", "Expert") > 0
            saved=app.save_data.leaderboard("White Dwarf","Expert")
            assert len(saved)==1
            assert saved[0]==app.engine.result
            assert app.settings["profile"]["flights"]==1
            app.show_over()
            assert app.settings["profile"]["flights"]==1
            assert app.save_data.leaderboard("White Dwarf","Expert")==saved
            assert SaveData(app.save_data.path).leaderboard("White Dwarf","Expert")==saved
            app.save_data.record_run("White Dwarf","Expert",RunResult(1440,9,15000))
            app.save_data.record_run("White Dwarf","Expert",RunResult(750,4,8500))
            app.show_profile()
            assert app.settings["profile"]["flights"]==3

        def profile_full():
            capture("profile")
            app.show_records(back="sectors")
            assert app.page=="records"
            assert app.records_sector.text=="White Dwarf"

        def records_full():
            capture("records")
            app.records_sector.is_open = True

        def records_dropdown():
            capture("records-dropdown")
            app.records_sector._dropdown.select("Joven")
            assert app.records_sector.text=="Joven"
            app.records_difficulty.text="Beginner"

        def resize_records():
            assert app.records_sector._dropdown.parent is None
            Window.size = (760,490)

        def records_small():
            capture("records-small")
            assert not app.records_sector.is_open
            app.leave_records()
            assert app.page=="sectors"
            app.start_run()
            assert app.engine.score == 0
            assert app.view.effects.crash_age is None
            app.pause_run()
            app.show_sectors()
            Window.size = (760,490)

        def finish():
            verify_sector_previews()
            capture("sectors-small")
            assert app.page == "sectors"
            app.set_difficulty("Beginner")
            app.show_sectors()
            Window.size = (1200,720)
            app.choose(SECTORS[1])

        def beginner():
            assert app.page == "flight"
            assert app.engine.difficulty == "Beginner"
            finish_countdown()
            assert all(len(row.columns) == 1 + abs(row.exit-row.entry)
                       for row in app.engine.visible_rows())
            capture("beginner-flight")
            print("GUI smoke passed", flush=True)

        actions = iter((go_home, home, profile_empty, records_empty, settings, reset_dialog, sectors, countdown, after_launch, flight, pause, turn, stage, crash, crash_visible, over, profile_full, records_full, records_dropdown, resize_records, records_small, finish, beginner))
        failure = []

        def step(_dt):
            try:
                next(actions)()
                # Capture stable layouts, not the intermediate menu fade.
                if app.page not in ("flight","over"):
                    Animation.cancel_all(app.overlay)
                    app.overlay.opacity = 1
                if app.page == "home":
                    Animation.cancel_all(app.home_title)
                    app.home_title.opacity = 1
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
