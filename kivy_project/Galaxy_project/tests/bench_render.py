"""Measure the live Kivy loop with a deterministic test pilot (not a unit test)."""
from pathlib import Path
import statistics
import os
import sys
import tempfile
from time import perf_counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import GalaxyJourneyApp
from kivy.clock import Clock
from kivy.core.window import Window
from journey_engine import SECTORS, State


def run():
    with tempfile.TemporaryDirectory() as directory:
        class BenchmarkApp(GalaxyJourneyApp):
            def _get_user_data_dir(self):
                return directory

        app=BenchmarkApp()
        samples=[]
        start=None
        failure=[]
        def initialize(_):
            nonlocal start
            app.event.cancel()
            Window.size=(1200,720)
            app.view.reduced_effects = os.environ.get('GALAXY_BENCH_REDUCED') == '1'
            app.choose(SECTORS[4])
            while app.countdown.waiting:
                app.tick(.25)
            app.engine.seed=15
            app.engine.start()
            app.view.effects.reset()
            start=perf_counter()
            Clock.schedule_interval(frame,1/60)

        def frame(dt):
            try:
                begin=perf_counter()
                e=app.engine
                target=e.path_x(e.distance+e.speed*.09)
                e.advance(dt,max(-1,min(1,12*(target-e.x)/e.lateral_limit)))
                if e.state is not State.RUNNING:
                    raise RuntimeError("Test pilot left track")
                app.view.effects.observe(e.stage,e.result.turns,e.elapsed)
                app.view.draw()
                app.update_hud()
                samples.append(1000*(perf_counter()-begin))
                if len(samples)>=int(os.environ.get('GALAXY_BENCH_FRAMES','300')):
                    duration=perf_counter()-start
                    p95=sorted(samples)[int(.95*(len(samples)-1))]
                    print(f"Reduced effects: {app.view.reduced_effects} | Frames: {len(samples)} | wall time: {duration:.2f} s | "
                          f"callback rate: {len(samples)/duration:.1f} fps | "
                          f"CPU update median: {statistics.median(samples):.2f} ms | p95: {p95:.2f} ms")
                    app.stop()
                    return False
            except Exception as exc:
                failure.append(exc)
                app.stop()
                return False
        Clock.schedule_once(initialize,.5)
        app.run()
        if failure:
            raise failure[0]


if __name__=="__main__":
    run()
