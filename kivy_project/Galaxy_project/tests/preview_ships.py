"""Render candidate silhouettes against approved artwork, for review only."""
from pathlib import Path
import os
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from main import GalaxyJourneyApp
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.widget import Widget
from kivy.graphics import Color, Line, Triangle
from journey_ui import label, panel
from journey_theme import ACCENT, MUTED, TEXT as WHITE
from journey_ship import SHIPS, draw_candidate


class Candidate(Widget):
    def __init__(self, ship, **kwargs):
        super().__init__(**kwargs)
        self.ship = ship
        self.bind(pos=self.draw, size=self.draw)

    def draw(self,*_):
        cx,cy = self.center
        scale=min(self.width*.28,self.height*.56)
        self.canvas.clear()
        with self.canvas:
            Color(*ACCENT[:3],.24)
            Line(circle=(cx,cy,scale*1.17),width=1)
            Color(*ACCENT[:3],.40)
            Triangle(points=(cx-scale*.15,cy-scale*.48,cx+scale*.15,cy-scale*.48,cx,cy-scale*.92))
            draw_candidate(self.ship,cx,cy,scale,ACCENT)


def run():
    output=Path(os.environ.get("GALAXY_SCREENSHOTS",".")).resolve()
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        class ReviewApp(GalaxyJourneyApp):
            def _get_user_data_dir(self):
                return d
        app=ReviewApp()
        def show(_):
            outer,card=app.screen_panel(.94,.90)
            card.add_widget(label("STARCRAFT CONCEPTS",27,WHITE,bold=True,size_hint_y=.13))
            grid=BoxLayout(spacing=10)
            for ship in SHIPS:
                tile=BoxLayout(orientation="vertical",padding=8,spacing=4)
                panel(tile,(.05,.06,.10,.65),10)
                tile.add_widget(Candidate(ship))
                tile.add_widget(label(ship.name,17,ACCENT,bold=True,size_hint_y=.17))
                tile.add_widget(label(ship.description,13,MUTED,size_hint_y=.14))
                grid.add_widget(tile)
            card.add_widget(grid)
            card.add_widget(label("Review only  •  Same center point, scale and sector tint",
                                  14,MUTED,size_hint_y=.12))
            app.replace_overlay("ship-review",outer)
            Clock.schedule_once(capture,.7)
        def capture(_):
            from kivy.core.window import Window
            Window.screenshot(name=str(output/"ship-concepts.png"))
            app.stop()
        Clock.schedule_once(show,.5)
        app.run()


if __name__=="__main__":
    run()
