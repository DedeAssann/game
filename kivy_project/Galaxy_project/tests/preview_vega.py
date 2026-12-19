"""Capture Vega at actual game scale and a real simulated lateral velocity."""
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import GalaxyJourneyApp
from kivy.clock import Clock
from kivy.core.window import Window
from journey_engine import SECTORS, State


def run():
    output=Path(os.environ.get("GALAXY_SCREENSHOTS",".")).resolve()
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        class ReviewApp(GalaxyJourneyApp):
            def _get_user_data_dir(self):
                return d
        app=ReviewApp()
        failure=[]
        samples=iter(((SECTORS[1],276,False,"vega-left"),
                      (SECTORS[3],275,False,"vega-right"),
                      (SECTORS[4],275,True,"vega-reduced")))

        def prepare(_):
            try:
                app.event.cancel()
                sector,key,reduced,name=next(samples)
                app.view.reduced_effects=reduced
                app.choose(sector)
                while app.countdown.waiting:
                    app.tick(.25)
                for _ in range(3):
                    app.tick(.25)
                app.key_down(None,key)
                app.tick(.10)
                app.key_up(None,key)
                assert app.engine.state is State.RUNNING
                assert abs(app.engine.bank)>.7
                Clock.schedule_once(lambda _:capture(name),.3)
            except StopIteration:
                app.stop()
            except Exception as exc:
                failure.append(exc)
                app.stop()

        def capture(name):
            Window.screenshot(name=str(output/(name+".png")))
            Clock.schedule_once(prepare,.1)

        Clock.schedule_once(prepare,.5)
        app.run()
        if failure:
            raise failure[0]


if __name__=="__main__":
    run()
