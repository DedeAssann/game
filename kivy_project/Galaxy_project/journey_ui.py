"""Kivy presentation and input for Galaxy Journey 1.0."""
from math import sin
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage
from kivy.logger import Logger
from kivy.graphics import Color, Ellipse, Line, Quad, Rectangle, RoundedRectangle, Triangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget

from journey_engine import Journey, State, SECTORS, DIFFICULTIES, LOOKAHEAD, CELL_DEPTH, MAX_LANE, cell_left, cell_world_bounds
from journey_art import background_path, cover_tex_coords
from journey_storage import SaveData
from journey_audio import Audio

WHITE = (.90, .95, 1, 1)
MUTED = (.58, .72, .85, 1)
CYAN = (.36, .86, 1, 1)
DARK = (.025, .045, .082, .91)
_ART_CACHE = {}


def label(text, size=17, color=WHITE, **kwargs):
    return Label(text=text, font_size=sp(size), color=color, **kwargs)


def panel(widget, rgba=DARK, radius=12, stroke=(.22, .42, .58, .55)):
    with widget.canvas.before:
        Color(*rgba)
        back = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])
        Color(*stroke)
        border = Line(rounded_rectangle=(*widget.pos, *widget.size, dp(radius)), width=1.1)

    def sync(*_):
        back.pos, back.size = widget.pos, widget.size
        border.rounded_rectangle = (*widget.pos, *widget.size, dp(radius))
    widget.bind(pos=sync, size=sync)
    return widget


def background_texture(sector):
    """Lazy cache of seven approved image objects; missing files have a safe fallback."""
    if sector.name not in _ART_CACHE:
        try:
            path = background_path(sector.name)
            if not path.is_file():
                raise FileNotFoundError(path)
            _ART_CACHE[sector.name] = CoreImage(str(path))
        except Exception as exc:
            Logger.warning(f"Galaxy: Background {sector.name} unavailable: {exc}")
            _ART_CACHE[sector.name] = None
    image = _ART_CACHE[sector.name]
    return image.texture if image else None


def button(text, callback, accent=CYAN, primary=False, **kwargs):
    bg = kwargs.pop("background_color", (.065, .115, .18, .95))
    if primary:
        bg = (*accent[:3], .96)
    widget = Button(text=text, font_size=sp(kwargs.pop("text_size_sp", 16)),
                    bold=True, color=(.02,.06,.10,1) if primary else accent,
                    background_normal="", background_down="",
                    background_color=(0,0,0,0), **kwargs)
    with widget.canvas.before:
        fill = Color(*bg)
        shape = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(8)])
        Color(*accent[:3], .5)
        outline = Line(rounded_rectangle=(*widget.pos,*widget.size,dp(8)),width=1)
    def sync(*_):
        shape.pos, shape.size = widget.pos, widget.size
        outline.rounded_rectangle = (*widget.pos,*widget.size,dp(8))
        fill.rgba = tuple(min(1., v+.10) for v in bg[:3]) + (bg[3],) if widget.state == "down" else bg
    widget.bind(pos=sync,size=sync,state=sync)
    widget.bind(on_release=lambda *_: callback())
    return widget


def sector_card(sector, best, callback):
    """An image-backed sector selector, with a readable information band."""
    widget = Button(text=f"[b]{sector.name.upper()}[/b]\n"
                         f"[size=12sp]{sector.description}[/size]\n"
                         f"[size=11sp]BEST  {best:05d}[/size]",
                    font_size=sp(16), markup=True, halign="left", valign="bottom",
                    color=WHITE, background_normal="", background_down="",
                    background_color=(0,0,0,0), padding=(dp(10),dp(8)))
    texture = background_texture(sector)
    with widget.canvas.before:
        Color(*sector.sky,1)
        fallback = RoundedRectangle(radius=[dp(10)])
        Color(1,1,1,1)
        art = RoundedRectangle(texture=texture, radius=[dp(10)]) if texture else None
        shade = Color(.02,.035,.065,.75)
        band = RoundedRectangle(radius=[dp(10)])
        Color(*sector.accent,.7)
        outline = Line(width=1.2)
    def sync(*_):
        fallback.pos, fallback.size = widget.pos, widget.size
        if art:
            art.pos, art.size = widget.pos, widget.size
            art.tex_coords = cover_tex_coords(texture.size, widget.size,texture.tex_coords)
        band.pos = widget.pos
        band.size = (widget.width,min(widget.height,dp(65)))
        outline.rounded_rectangle = (*widget.pos,*widget.size,dp(10))
        widget.text_size = (max(0,widget.width-dp(20)),max(0,widget.height-dp(16)))
        shade.a = .88 if widget.state == "down" else .75
    widget.bind(pos=sync,size=sync,state=sync)
    widget.bind(on_release=lambda *_:callback())
    sync()
    return widget


class FlightView(Widget):
    """Approved sector artwork with a projected, grid-aligned flight corridor."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.engine = Journey()
        self.flight = False
        self.bind(size=lambda *_: self.draw(), pos=lambda *_: self.draw())

    def draw(self):
        w, h = self.size
        if w <= 1 or h <= 1:
            return
        ox, oy = self.pos
        sector = self.engine.sector
        accent = sector.accent
        distance = self.engine.distance
        horizon = oy + h * .53

        def project(z, x):
            perspective = 1 / (1 + z * .085)
            return ox + w * .5 + (x - self.engine.x) * w * .23 * perspective, horizon - h * .43 * perspective

        self.canvas.clear()
        with self.canvas:
            Color(*sector.sky, 1)
            Rectangle(pos=self.pos, size=self.size)
            texture = background_texture(sector)
            if texture:
                Color(1,1,1,1)
                Rectangle(pos=self.pos, size=self.size, texture=texture,
                          tex_coords=cover_tex_coords(texture.size,self.size,texture.tex_coords))
            if self.flight:
                # The artwork stays undistorted and the lower flight area remains readable.
                Color(.015,.025,.05,.22)
                Rectangle(pos=self.pos,size=(w,h*.52))

            if self.flight:
                Color(*accent, .26)
                Line(points=(ox, horizon, ox+w, horizon), width=1)
                # All tiles and grid lines share the same world coordinates.
                # Clip only the near/far visible part of a row; never move its
                # lateral edges away from the underlying grid.
                rows = self.engine.visible_rows()
                grid_left, grid_right = -MAX_LANE-3, MAX_LANE+4
                for column in range(grid_left, grid_right+1):
                    x = cell_left(column)
                    Line(points=(*project(0, x), *project(LOOKAHEAD, x)), width=.65)
                for row in rows:
                    z = row.index * CELL_DEPTH - distance
                    if 0 <= z <= LOOKAHEAD:
                        Line(points=(*project(z, cell_left(grid_left)),
                                     *project(z, cell_left(grid_right))), width=.65)

                for row in reversed(rows):
                    for column in row.columns:
                        x0, world_z0, x1, world_z1 = cell_world_bounds(column, row.index)
                        z0 = max(0., world_z0 - distance)
                        z1 = min(LOOKAHEAD, world_z1 - distance)
                        if z1 <= z0:
                            continue
                        corners = (*project(z0, x0), *project(z0, x1),
                                   *project(z1, x1), *project(z1, x0))
                        Color(*accent, .33)
                        Quad(points=corners)
                        Color(*accent, .92)
                        Line(points=(*corners, *corners[:2]), width=1.35)

                # Player's ship sits exactly on the collision test plane.
                cx, cy = project(0, self.engine.x)
                s = min(w, h) * .041
                bank = self.engine.steering * s * .25
                for i in range(9, 0, -1):
                    fade = i / 9
                    flicker = .8 + .2*sin(distance*6 + i)
                    Color(*accent, .20 * (1-fade) * flicker)
                    Ellipse(pos=(cx-s*.18-bank*fade, cy-s*.35-i*s*.19),
                            size=(s*.36, s*.6))
                Color(*accent, .38)
                Triangle(points=(cx+bank,cy+s*1.18,cx-s*1.2,cy-s*.48,cx+s*1.2,cy-s*.48))
                Color(.86,.95,1,1)
                Triangle(points=(cx+bank,cy+s*.95,cx-s*.82,cy-s*.42,cx+s*.82,cy-s*.42))
                Color(*accent, 1)
                Triangle(points=(cx+bank,cy+s*.65,cx-s*.18,cy-s*.14,cx+s*.18,cy-s*.14))


class GalaxyJourneyApp(App):
    title = "Galaxy Journey | 1.0"
    use_kivy_settings = False

    def build(self):
        Window.minimum_width = 760
        Window.minimum_height = 490
        self.save_data = SaveData(Path(self.user_data_dir) / "journey-v1.json")
        self.settings = self.save_data.data
        self.audio = Audio(self.user_data_dir, self.settings)
        self.sector = SECTORS[0]
        self.keys = set()
        self.touch_direction = {}
        self.root_box = FloatLayout()
        self.view = FlightView()
        self.root_box.add_widget(self.view)
        self.overlay = None
        self.page = ""
        self.hud = None
        self.recorded = False
        self.last_score = 0
        self.new_record = False
        Window.bind(on_key_down=self.key_down, on_key_up=self.key_up,
                    on_focus=self.on_focus)
        Window.fullscreen = "auto" if self.settings["fullscreen"] else False
        self.root_box.bind(size=lambda *_: self.view.draw())
        # Touches not consumed by buttons steer the ship.
        self.root_box.bind(on_touch_down=self.touch_down, on_touch_up=self.touch_up,
                           on_touch_move=self.touch_move)
        self.show_home()
        self.event = Clock.schedule_interval(self.tick, 1 / 60)
        return self.root_box

    @property
    def engine(self):
        return self.view.engine

    def replace_overlay(self, page, widget, flight=False):
        if self.overlay is not None:
            self.root_box.remove_widget(self.overlay)
        self.overlay = widget
        self.root_box.add_widget(widget)
        self.page = page
        self.view.flight = flight
        self.keys.clear()
        self.touch_direction.clear()
        self.view.draw()

    def screen_panel(self, width=.68, height=.77):
        outer = FloatLayout()
        card = BoxLayout(orientation="vertical", spacing=dp(12), padding=dp(20),
                         size_hint=(width, height), pos_hint={"center_x": .5, "center_y": .5})
        panel(card)
        outer.add_widget(card)
        return outer, card

    def show_home(self):
        self.audio.playing(False)
        self.view.engine = Journey(self.sector, self.settings["difficulty"])
        outer = FloatLayout()
        card = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(20),
                         size_hint=(.44,.69),pos_hint={"x":.046,"center_y":.5})
        panel(card, (.025,.045,.082,.92), 16, (.30,.62,.86,.55))
        outer.add_widget(card)
        card.add_widget(label("GALAXY", 49, CYAN, bold=True))
        card.add_widget(label("J O U R N E Y", 23, WHITE, bold=True))
        card.add_widget(label("Follow the corridor. Survive the stars.", 14, MUTED))
        card.add_widget(button("SELECT SECTOR", self.show_sectors, primary=True))
        row = BoxLayout(spacing=dp(9))
        row.add_widget(button("SETTINGS", self.show_settings))
        row.add_widget(button("EXIT", self.stop))
        card.add_widget(row)
        card.add_widget(label("ARROWS / A Q D  |  ESC PAUSE", 13, MUTED))
        self.replace_overlay("home", outer)

    def show_sectors(self):
        self.audio.playing(False)
        outer, card = self.screen_panel(.94, .94)
        card.spacing=dp(10)
        card.padding=dp(16)
        header = BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(8))
        header.add_widget(label("SELECT SECTOR", 26, CYAN, bold=True))
        header.add_widget(label(self.settings["difficulty"].upper(), 14, MUTED,size_hint_x=.4))
        header.add_widget(button("BACK", self.show_home, size_hint_x=.25))
        card.add_widget(header)
        grid = BoxLayout(orientation="vertical",spacing=dp(9))
        for sectors in (SECTORS[:4], SECTORS[4:]):
            row = BoxLayout(spacing=dp(9))
            for sector in sectors:
                best = self.save_data.best(sector.name, self.settings["difficulty"])
                row.add_widget(sector_card(sector,best,lambda s=sector:self.choose(s)))
            grid.add_widget(row)
        card.add_widget(grid)
        self.replace_overlay("sectors", outer)

    def choose(self, sector):
        self.sector = sector
        self.view.engine = Journey(sector, self.settings["difficulty"])
        self.start_run()

    def start_run(self):
        self.view.engine = Journey(self.sector, self.settings["difficulty"])
        self.engine.start()
        self.recorded = False
        self.new_record = False
        self.audio.playing(True)
        self.audio.effect("start")
        self.show_flight()

    def show_flight(self):
        outer = FloatLayout()
        accent = (*self.sector.accent,1)
        top = BoxLayout(size_hint=(.95,None), height=dp(68),
                        pos_hint={"center_x":.5,"top":.985},spacing=dp(10),padding=dp(7))
        panel(top,(.025,.045,.08,.82),9,(*self.sector.accent,.50))
        self.hud = {}
        for key, title in (("score","SCORE"), ("sector","SECTOR"), ("speed","VELOCITY"), ("best","RECORD")):
            metric = BoxLayout(orientation="vertical",padding=(dp(2),dp(1)),spacing=dp(1))
            metric.add_widget(label(title, 11, MUTED,size_hint_y=.35))
            self.hud[key] = label("", 21 if key!="sector" else 17,
                                  accent if key=="score" else WHITE,bold=True)
            metric.add_widget(self.hud[key])
            top.add_widget(metric)
        top.add_widget(button("II", self.pause_run, size_hint_x=None,width=dp(55),
                              accent=accent,primary=False,text_size_sp=20))
        outer.add_widget(top)
        controls = label("LEFT / A / Q    STEER    D / RIGHT  |  ESC PAUSE", 12, MUTED,
                         size_hint=(1,None),height=dp(23),pos_hint={"center_x":.5,"y":0})
        outer.add_widget(controls)
        self.replace_overlay("flight", outer, True)
        self.update_hud()

    def update_hud(self):
        if self.page != "flight":
            return
        self.hud["score"].text = f"{self.engine.score:05d}"
        self.hud["sector"].text = self.sector.name.upper()
        self.hud["speed"].text = f"{self.engine.speed:.1f} u/s"
        self.hud["best"].text = f"{self.save_data.best(self.sector.name,self.engine.difficulty):05d}"

    def pause_run(self):
        if self.engine.state is not State.RUNNING:
            return
        self.engine.pause()
        self.audio.playing(False)
        outer, card = self.screen_panel(.46,.51)
        card.add_widget(label("PAUSED", 35, CYAN, bold=True))
        card.add_widget(button("RESUME", self.resume_run, primary=True))
        card.add_widget(button("RESTART", self.start_run))
        card.add_widget(button("SECTOR MENU", self.show_sectors))
        self.replace_overlay("pause", outer, True)

    def resume_run(self):
        self.engine.resume()
        self.audio.playing(True)
        self.show_flight()

    def show_over(self):
        if not self.recorded:
            self.last_score = self.engine.score
            self.new_record = self.save_data.record(self.sector.name, self.engine.difficulty, self.last_score)
            self.recorded = True
        self.audio.playing(False)
        self.audio.effect("over")
        outer, card = self.screen_panel(.52,.61)
        card.add_widget(label("SIGNAL LOST", 35, (*self.sector.accent,1), bold=True))
        card.add_widget(label(f"{self.last_score:05d}", 41, bold=True))
        card.add_widget(label("NEW RECORD" if self.new_record else
                              f"RECORD  {self.save_data.best(self.sector.name,self.engine.difficulty):05d}",
                              17, MUTED))
        if self.save_data.error:
            card.add_widget(label("Record stored for this session only", 13, MUTED))
        card.add_widget(button("RETRY", self.start_run,primary=True))
        card.add_widget(button("SECTOR MENU", self.show_sectors))
        self.replace_overlay("over", outer, True)

    def show_settings(self):
        outer, card = self.screen_panel(.83,.88)
        card.add_widget(label("FLIGHT SETTINGS", 30, CYAN, bold=True))
        card.add_widget(label("DIFFICULTY", 15, MUTED))
        row = BoxLayout(spacing=dp(5))
        for difficulty in DIFFICULTIES:
            row.add_widget(button(difficulty, lambda value=difficulty: self.set_difficulty(value),
                                  accent=CYAN if difficulty == self.settings["difficulty"] else MUTED,
                                  background_color=(.11,.26,.38,1) if difficulty == self.settings["difficulty"]
                                  else (.08,.15,.24,1)))
        card.add_widget(row)
        row = BoxLayout(spacing=dp(8))
        for key, title in (("music","MUSIC"), ("sfx","SFX"), ("fullscreen","FULLSCREEN")):
            row.add_widget(button(f"{title} {'ON' if self.settings[key] else 'OFF'}",
                                  lambda item=key: self.toggle(item)))
        card.add_widget(row)
        card.add_widget(label("MASTER VOLUME", 15, MUTED))
        slider = Slider(min=0,max=1,value=self.settings["volume"], step=.05)
        slider.bind(value=self.volume)
        slider.bind(on_touch_up=lambda *_: self.save_data.save())
        card.add_widget(slider)
        card.add_widget(label("Scores are stored locally for each sector and difficulty.", 14, MUTED))
        bottom = BoxLayout(spacing=dp(10))
        bottom.add_widget(button("RESET RECORDS", self.confirm_reset, accent=(1,.65,.6,1)))
        bottom.add_widget(button("BACK TO HOME", self.show_home,primary=True))
        card.add_widget(bottom)
        self.replace_overlay("settings", outer)

    def confirm_reset(self):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        popup = Popup(title="Reset all local scores?", content=layout, size_hint=(.52,.38))
        layout.add_widget(label("This cannot be undone.", 15, MUTED))
        buttons = BoxLayout(spacing=dp(10))
        buttons.add_widget(button("CANCEL", popup.dismiss))
        def reset():
            self.settings["records"].clear()
            self.save_data.save()
            popup.dismiss()
        buttons.add_widget(button("RESET", reset, accent=(1,.65,.6,1)))
        layout.add_widget(buttons)
        popup.open()

    def set_difficulty(self, difficulty):
        self.settings["difficulty"] = difficulty
        self.save_data.save()
        self.show_settings()

    def toggle(self, key):
        self.settings[key] = not self.settings[key]
        if key == "fullscreen":
            Window.fullscreen = "auto" if self.settings[key] else False
        self.audio.apply()
        self.save_data.save()
        self.show_settings()

    def volume(self, _widget, value):
        self.settings["volume"] = value
        self.audio.apply()

    def tick(self, dt):
        if self.page != "flight":
            return
        steer = int(bool(self.keys & {100, 275})) - int(bool(self.keys & {97, 113, 276}))
        if self.touch_direction:
            steer = list(self.touch_direction.values())[-1]
        self.engine.advance(dt, steer)
        self.view.draw()
        self.update_hud()
        if self.engine.state is State.OVER:
            self.show_over()

    def key_down(self, _window, key, *_):
        if key == 27:
            if self.page == "flight":
                self.pause_run()
            elif self.page == "pause":
                self.resume_run()
            elif self.page in ("sectors","settings"):
                self.show_home()
            elif self.page == "over":
                self.show_sectors()
            return True
        if self.page == "flight" and key in (97,100,113,275,276):
            self.keys.add(key)
            return True
        if key in (13,32) and self.page == "over":
            self.start_run()
            return True
        return False

    def key_up(self, _window, key, *_):
        self.keys.discard(key)

    def touch_down(self, _widget, touch):
        if self.page == "flight" and touch.y < self.root_box.height * .83:
            self.touch_direction[touch.uid] = -1 if touch.x < self.root_box.center_x else 1

    def touch_move(self, _widget, touch):
        if self.page == "flight" and touch.uid in self.touch_direction:
            self.touch_direction[touch.uid] = -1 if touch.x < self.root_box.center_x else 1

    def touch_up(self, _widget, touch):
        self.touch_direction.pop(touch.uid, None)

    def on_focus(self, _window, focused):
        if not focused and self.page == "flight":
            self.pause_run()

    def on_stop(self):
        self.audio.playing(False)
        self.event.cancel()
        self.save_data.save()
        Window.unbind(on_key_down=self.key_down, on_key_up=self.key_up, on_focus=self.on_focus)
