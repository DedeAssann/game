"""Kivy presentation and input for Galaxy Journey 1.0."""
from math import sin
from pathlib import Path

from kivy.app import App
from kivy.animation import Animation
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
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget

from journey_engine import Journey, State, SECTORS, DIFFICULTIES, LOOKAHEAD, CELL_DEPTH, MAX_LANE, cell_left, cell_world_bounds
from journey_art import background_path, cover_tex_coords
from journey_storage import SaveData
from journey_score import TOP_COUNT, TURN_BONUS, POINTS_PER_UNIT
from journey_profile import achievements
from journey_countdown import Countdown
from journey_audio import Audio
from journey_glass import glass_surface, sheen_texture
from journey_theme import (TEXT as WHITE, MUTED, ACCENT, RECORD, GLASS, GLASS_EDGE,
                           CONTROL, CONTROL_EDGE, REFLECTION, button_palette, sector_ui_accent, sector_edge)
from journey_progression import STAGE_COUNT
from journey_effects import (FlightEffects, CRASH_DURATION, speed_ratio, flow_streaks,
                             exhaust_sparks, crash_sparks)

_ART_CACHE = {}


def label(text, size=17, color=WHITE, **kwargs):
    return Label(text=text, font_size=sp(size), color=color, outline_width=1,
                 outline_color=(.01,.025,.05,.80), **kwargs)


def panel(widget, rgba=GLASS, radius=12, stroke=GLASS_EDGE):
    return glass_surface(widget, rgba, radius, stroke)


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


def button(text, callback, accent=None, primary=False, role=None, **kwargs):
    fill, edge, fg = button_palette(role or ("primary" if primary else "secondary"),accent)
    widget = Button(text=text, font_size=sp(kwargs.pop("text_size_sp", 16)),
                    bold=True, color=fg,
                    background_normal="", background_down="",
                    background_color=(0,0,0,0), **kwargs)
    glass_surface(widget, fill, 8, edge, interactive=True)
    widget.bind(on_release=lambda *_: callback())
    return widget


class GlassOption(SpinnerOption):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = self.background_down = ""
        self.background_color = (0,0,0,0)
        self.color = WHITE
        glass_surface(self, (.075,.082,.12,.97), 7, CONTROL_EDGE, interactive=True)


def glass_spinner(**kwargs):
    widget = Spinner(background_normal="", background_down="", background_color=(0,0,0,0),
                     color=WHITE, font_size=sp(16), option_cls=GlassOption, **kwargs)
    glass_surface(widget, CONTROL, 8, CONTROL_EDGE, interactive=True)
    return widget


class GlassSlider(Slider):
    """Native Slider interaction with the shared silver/lavender palette."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.canvas.clear()
        with self.canvas:
            Color(*CONTROL_EDGE)
            self.track = RoundedRectangle(radius=[dp(3)])
            Color(*ACCENT)
            self.filled = RoundedRectangle(radius=[dp(3)])
            Color(*WHITE)
            self.knob = Ellipse()
            Color(*ACCENT)
            self.knob_inner = Ellipse()
        self.bind(pos=self.sync_glass,size=self.sync_glass,value=self.sync_glass)
        self.sync_glass()

    def sync_glass(self,*_):
        left = self.x+self.padding
        right = self.right-self.padding
        x,y = self.value_pos
        self.track.pos = (left,y-dp(2))
        self.track.size = (max(0,right-left),dp(4))
        self.filled.pos = self.track.pos
        self.filled.size = (max(0,x-left),dp(4))
        self.knob.pos,self.knob.size = (x-dp(8),y-dp(8)),(dp(16),dp(16))
        self.knob_inner.pos,self.knob_inner.size = (x-dp(5),y-dp(5)),(dp(10),dp(10))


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
        shade = Color(.037,.045,.075,.68)
        band = RoundedRectangle(radius=[dp(10)])
        Color(*REFLECTION[:3], .55)
        shine = RoundedRectangle(texture=sheen_texture(), radius=[dp(10)])
        Color(*sector_edge(sector.accent,.78))
        outline = Line(width=1.2)
    def sync(*_):
        fallback.pos, fallback.size = widget.pos, widget.size
        if art:
            art.pos, art.size = widget.pos, widget.size
            art.tex_coords = cover_tex_coords(texture.size, widget.size,texture.tex_coords)
        shine.pos, shine.size = widget.pos, widget.size
        band.pos = widget.pos
        band.size = (widget.width,min(widget.height,dp(65)))
        outline.rounded_rectangle = (*widget.pos,*widget.size,dp(10))
        widget.text_size = (max(0,widget.width-dp(20)),max(0,widget.height-dp(16)))
        shade.a = .86 if widget.state == "down" else .72
    widget.bind(pos=sync,size=sync,state=sync)
    widget.bind(on_release=lambda *_:callback())
    sync()
    return widget


class FlightView(Widget):
    """Approved sector artwork with a projected, grid-aligned flight corridor."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.engine = Journey()
        self.effects = FlightEffects()
        self.flight = False
        self.reduced_effects = False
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
                intensity = speed_ratio(self.engine.speed,self.engine.cruise_speed)
                # Peripheral light streaks convey velocity without hiding the track.
                if self.effects.crash_age is None and not self.reduced_effects:
                    for streak in flow_streaks(distance,intensity):
                        x,y = ox+streak.x*w, oy+streak.y*h
                        Color(.76,.88,1,streak.alpha)
                        Line(points=(x,y,x+streak.dx*w,y+streak.dy*h),width=.9)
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
                        if not self.reduced_effects:
                            Color(*accent, .10)
                            Line(points=(*corners, *corners[:2]), width=3.0)
                        Color(*accent, .92)
                        Line(points=(*corners, *corners[:2]), width=1.35)

                # Player's ship sits exactly on the collision test plane.
                cx, cy = project(0, self.engine.x)
                s = min(w, h) * .041
                bank = self.engine.bank * s * .25
                age = self.effects.crash_age
                if age is None:
                    flicker = .90+.10*sin(self.engine.elapsed*38)
                    # Layered plume: colored halo, bright core and drifting exhaust.
                    flame = s*(.56+.86*intensity)*flicker
                    Color(*accent,.19)
                    Triangle(points=(cx-s*.38,cy-s*.32,cx+s*.38,cy-s*.32,
                                     cx-bank*.6,cy-s*.4-flame*1.35))
                    Color(*accent,.65)
                    Triangle(points=(cx-s*.19,cy-s*.32,cx+s*.19,cy-s*.32,
                                     cx-bank*.4,cy-s*.35-flame))
                    Color(.93,.98,1,.84)
                    Triangle(points=(cx-s*.10,cy-s*.31,cx+s*.10,cy-s*.31,
                                     cx,cy-s*.34-flame*.54))
                    for spark in (() if self.reduced_effects else exhaust_sparks(self.engine.elapsed,intensity,self.engine.bank)):
                        x,y = cx+spark.x*s,cy+spark.y*s
                        r=spark.size*s
                        Color(*accent,spark.alpha*.22)
                        Ellipse(pos=(x-r*1.5,y-r*1.5),size=(r*3,r*3))
                        Color(.91,.97,1,spark.alpha*.85)
                        Ellipse(pos=(x-r*.5,y-r*.5),size=(r,r))
                    Color(*accent, .38)
                    Triangle(points=(cx+bank,cy+s*1.18,cx-s*1.2,cy-s*.48,cx+s*1.2,cy-s*.48))
                    Color(.86,.95,1,1)
                    Triangle(points=(cx+bank,cy+s*.95,cx-s*.82,cy-s*.42,cx+s*.82,cy-s*.42))
                    Color(*accent, 1)
                    Triangle(points=(cx+bank,cy+s*.65,cx-s*.18,cy-s*.14,cx+s*.18,cy-s*.14))
                elif age < CRASH_DURATION:
                    t = age/CRASH_DURATION
                    # A local dissolving burst, no full-screen flash or camera shake.
                    radius = s*(.55+3.0*t)
                    Color(*accent,.20*(1-t))
                    Line(circle=(cx,cy,radius),width=4.5)
                    Color(*accent,.85*(1-t))
                    Line(circle=(cx,cy,radius),width=1.8)
                    Color(.90,.96,1,.28*(1-t)**2)
                    Ellipse(pos=(cx-radius*.55,cy-radius*.55),size=(radius*1.1,radius*1.1))
                    for spark in (() if self.reduced_effects else crash_sparks(age)):
                        r=spark.size*s
                        x,y=cx+spark.x*s,cy+spark.y*s
                        Color(*accent,spark.alpha*.75)
                        Ellipse(pos=(x-r,y-r),size=(2*r,2*r))
                        Color(1,.95,.83,spark.alpha)
                        Ellipse(pos=(x-r*.40,y-r*.40),size=(r*.8,r*.8))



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
        self.view.reduced_effects = self.settings["reduced_effects"]
        self.countdown = Countdown()
        self.root_box.add_widget(self.view)
        self.overlay = None
        self.page = ""
        self.hud = None
        self.recorded = False
        self.last_result = None
        self.new_record = False
        Window.bind(on_key_down=self.key_down, on_key_up=self.key_up,
                    on_focus=self.on_focus)
        Window.fullscreen = "auto" if self.settings["fullscreen"] else False
        self.root_box.bind(size=lambda *_: self.view.draw())
        # Touches not consumed by buttons steer the ship.
        self.root_box.bind(on_touch_down=self.touch_down, on_touch_up=self.touch_up,
                           on_touch_move=self.touch_move)
        self.show_home()
        if not self.settings["reduced_effects"]:
            self.home_title.opacity = .15
            Animation(opacity=1.,duration=.65,t="out_quad").start(self.home_title)
        self.event = Clock.schedule_interval(self.tick, 1 / 60)
        return self.root_box

    @property
    def engine(self):
        return self.view.engine

    def replace_overlay(self, page, widget, flight=False):
        if self.overlay is not None:
            Animation.cancel_all(self.overlay)
            self.root_box.remove_widget(self.overlay)
        self.overlay = widget
        self.root_box.add_widget(widget)
        self.page = page
        self.view.flight = flight
        self.keys.clear()
        self.touch_direction.clear()
        self.view.draw()
        if page not in ("flight", "over") and not self.settings["reduced_effects"]:
            widget.opacity = .25
            Animation(opacity=1.,duration=.20,t="out_quad").start(widget)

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
        self.view.effects.reset()
        outer = FloatLayout()
        card = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(20),
                         size_hint=(.48,.76),pos_hint={"x":.046,"center_y":.5})
        panel(card, (.045,.052,.082,.58), 16, (.68,.70,.82,.59))
        outer.add_widget(card)
        self.home_title = label("GALAXY",49,ACCENT,bold=True)
        card.add_widget(self.home_title)
        card.add_widget(label("J O U R N E Y", 23, WHITE, bold=True))
        card.add_widget(label("Follow the corridor. Survive the stars.", 14, MUTED))
        card.add_widget(button("SELECT SECTOR", self.show_sectors, primary=True))
        row = BoxLayout(spacing=dp(9))
        row.add_widget(button("PILOT", self.show_profile, text_size_sp=14))
        row.add_widget(button("RECORDS", self.show_records, text_size_sp=14))
        card.add_widget(row)
        row = BoxLayout(spacing=dp(9))
        row.add_widget(button("SETTINGS", self.show_settings, text_size_sp=14))
        row.add_widget(button("EXIT", self.stop, text_size_sp=14))
        card.add_widget(row)
        card.add_widget(label("ARROWS / A Q D  |  ESC PAUSE", 13, MUTED))
        self.replace_overlay("home", outer)

    def show_sectors(self):
        self.audio.playing(False)
        outer, card = self.screen_panel(.94, .94)
        card.spacing=dp(10)
        card.padding=dp(16)
        header = BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(8))
        header.add_widget(label("SELECT SECTOR", 26, WHITE, bold=True))
        header.add_widget(label(self.settings["difficulty"].upper(), 14, MUTED,size_hint_x=.4))
        header.add_widget(button("RECORDS", lambda: self.show_records(back="sectors"), size_hint_x=.32, text_size_sp=14))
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

    def show_profile(self):
        self.audio.playing(False)
        outer, card = self.screen_panel(.84,.90)
        card.spacing = dp(7)
        header = BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(8))
        header.add_widget(label("PILOT PROFILE", 25, WHITE, bold=True))
        header.add_widget(button("BACK", self.show_home, size_hint_x=.28))
        card.add_widget(header)
        p = self.settings["profile"]
        stats = BoxLayout(spacing=dp(8),size_hint_y=None,height=dp(72))
        for title, value in (("FLIGHTS",p["flights"]),
                             ("DISTANCE",f'{p["distance_points"]/POINTS_PER_UNIT:,.1f} u'),
                             ("TURNS",p["turns"]),("BEST",p["best_score"])):
            tile = BoxLayout(orientation="vertical",spacing=dp(2),padding=dp(6))
            panel(tile,CONTROL,8,CONTROL_EDGE)
            tile.add_widget(label(title,11,MUTED))
            tile.add_widget(label(str(value),18,RECORD if title=="BEST" else WHITE,bold=True))
            stats.add_widget(tile)
        card.add_widget(stats)
        card.add_widget(label("ACHIEVEMENTS",16,WHITE,bold=True,size_hint_y=None,height=dp(26)))
        for name, value, target, description in achievements(p):
            row = BoxLayout(spacing=dp(7),padding=(dp(7),dp(2)))
            panel(row,(.10,.11,.15,.55),7,CONTROL_EDGE)
            unlocked = value >= target
            row.add_widget(label(name,15,RECORD if unlocked else WHITE,bold=True,size_hint_x=.32))
            row.add_widget(label(description,12,MUTED,size_hint_x=.46))
            row.add_widget(label("UNLOCKED" if unlocked else f"{min(100,int(100*value/target))}%",
                                 13,RECORD if unlocked else ACCENT,bold=True,size_hint_x=.22))
            card.add_widget(row)
        card.add_widget(label("Stats tracked since this update; resetting records keeps pilot progress.",
                              12,MUTED,size_hint_y=None,height=dp(27)))
        self.replace_overlay("profile",outer)

    def show_records(self, back="home"):
        self.audio.playing(False)
        self.records_back = back
        outer, card = self.screen_panel(.90, .90)
        card.spacing = dp(8)
        header = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        header.add_widget(label("FLIGHT RECORDS", 25, WHITE, bold=True))
        header.add_widget(button("BACK", self.leave_records, size_hint_x=.28))
        card.add_widget(header)
        filters = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        self.records_sector = glass_spinner(text=self.sector.name, values=tuple(s.name for s in SECTORS))
        self.records_difficulty = glass_spinner(text=self.settings["difficulty"], values=tuple(DIFFICULTIES))
        filters.add_widget(label("SECTOR", 12, MUTED, size_hint_x=.32))
        filters.add_widget(self.records_sector)
        filters.add_widget(label("DIFFICULTY", 12, MUTED, size_hint_x=.40))
        filters.add_widget(self.records_difficulty)
        card.add_widget(filters)
        self.records_table = BoxLayout(orientation="vertical", spacing=dp(4))
        card.add_widget(self.records_table)
        self.records_legacy = label("", 13, MUTED, size_hint_y=None, height=dp(25))
        card.add_widget(self.records_legacy)
        self.records_sector.bind(text=lambda *_: self.refresh_records())
        self.records_difficulty.bind(text=lambda *_: self.refresh_records())
        self.refresh_records()
        self.replace_overlay("records", outer)

    def leave_records(self):
        if self.records_back == "sectors":
            self.show_sectors()
        else:
            self.show_home()

    def refresh_records(self):
        sector, difficulty = self.records_sector.text, self.records_difficulty.text
        entries = self.save_data.leaderboard(sector, difficulty)
        self.records_table.clear_widgets()

        def table_row(values, heading=False, leader=False):
            row = BoxLayout(spacing=dp(4))
            if not heading:
                panel(row, (.10,.11,.15,.50), 7, (.58,.61,.72,.34))
            for value, width in zip(values, (.48,1.35,1.1,.85,1.0)):
                row.add_widget(label(str(value), 12 if heading else 15,
                                     MUTED if heading else RECORD if leader else WHITE,
                                     bold=leader, size_hint_x=width))
            self.records_table.add_widget(row)

        table_row(("RANK","SCORE","DISTANCE","TURNS","TIME"), heading=True)
        for i in range(TOP_COUNT):
            if i < len(entries):
                result = entries[i]
                table_row((i+1, f"{result.score:05d}", f"{result.distance:.1f} u",
                           result.turns, f"{result.duration:.1f} s"), leader=i==0)
            else:
                table_row((i+1, "—", "—", "—", "—"))
        legacy = self.save_data.legacy_best(sector, difficulty)
        self.records_legacy.text = (f"LEGACY DISTANCE-ONLY RECORD: {legacy:05d}  |  Archived separately"
                                    if legacy else "10 points per unit + 20 per completed turn")

    def choose(self, sector):
        self.sector = sector
        self.view.engine = Journey(sector, self.settings["difficulty"])
        self.start_run()

    def start_run(self):
        self.view.engine = Journey(self.sector, self.settings["difficulty"])
        self.engine.start()
        self.view.effects.reset()
        self.audio.set_intensity(speed_ratio(self.engine.speed,self.engine.cruise_speed))
        self.recorded = False
        self.new_record = False
        self.last_result = None
        self.audio.playing(False)
        self.countdown.start()
        self.show_flight()

    def show_flight(self):
        outer = FloatLayout()
        accent = sector_ui_accent(self.sector.accent)
        top = BoxLayout(size_hint=(.95,None), height=dp(68),
                        pos_hint={"center_x":.5,"top":.985},spacing=dp(10),padding=dp(7))
        panel(top,GLASS,9,sector_edge(self.sector.accent))
        self.hud = {}
        for key, title in (("score","SCORE"), ("sector","SECTOR"), ("speed","VELOCITY"), ("stage","STAGE"), ("best","RECORD")):
            metric = BoxLayout(orientation="vertical",padding=(dp(2),dp(1)),spacing=dp(1))
            metric_title = label(title, 11, MUTED,size_hint_y=.35)
            metric.add_widget(metric_title)
            if key == "best":
                self.hud["best_title"] = metric_title
            self.hud[key] = label("", 21 if key!="sector" else 17,
                                  accent if key=="score" else WHITE,bold=True)
            metric.add_widget(self.hud[key])
            top.add_widget(metric)
        top.add_widget(button("II", self.pause_run, size_hint_x=None,width=dp(55),
                              accent=accent,primary=False,text_size_sp=20))
        outer.add_widget(top)
        self.stage_notice = label("", 17, WHITE, bold=True, size_hint=(.42,None),
                                  height=dp(38),pos_hint={"center_x":.5,"top":.875},opacity=0)
        panel(self.stage_notice,(.09,.10,.15,.79),10,sector_edge(self.sector.accent,.82))
        outer.add_widget(self.stage_notice)
        self.turn_notice = label("", 16, (*self.sector.accent,1),bold=True,size_hint=(.22,None),
                                 height=dp(27),pos_hint={"center_x":.68,"y":.13},opacity=0)
        outer.add_widget(self.turn_notice)
        controls = label("LEFT / A / Q    STEER    D / RIGHT  |  ESC PAUSE", 12, MUTED,
                         size_hint=(1,None),height=dp(23),pos_hint={"center_x":.5,"y":0})
        outer.add_widget(controls)
        self.countdown_label = label("", 68, WHITE, bold=True,size_hint=(.26,.24),
                                     pos_hint={"center_x":.5,"center_y":.5})
        outer.add_widget(self.countdown_label)
        self.replace_overlay("flight", outer, True)
        self.update_hud()

    def update_hud(self):
        if self.page != "flight":
            return
        self.countdown_label.text = self.countdown.text
        self.countdown_label.opacity = 1 if self.countdown.text else 0
        self.hud["score"].text = f"{self.engine.score:05d}"
        self.hud["sector"].text = self.sector.name.upper()
        self.hud["speed"].text = "READY" if self.countdown.waiting else f"{self.engine.speed:.1f} u/s"
        self.hud["stage"].text = f"{self.engine.stage}/{STAGE_COUNT}"
        previous_best = self.save_data.best(self.sector.name, self.engine.difficulty)
        live_best = self.engine.score > previous_best
        self.hud["best"].text = f"{max(previous_best,self.engine.score):05d}"
        self.hud["best_title"].text = "NEW BEST" if live_best else "RECORD"
        self.hud["best"].color = RECORD if live_best else WHITE
        effects = self.view.effects
        self.stage_notice.text = f"STAGE {effects.last_stage}  •  ROUTE INTENSITY UP"
        self.stage_notice.opacity = effects.stage_opacity()
        self.turn_notice.text = f"+{effects.turn_delta*TURN_BONUS}"
        self.turn_notice.opacity = effects.turn_opacity()

    def pause_run(self):
        if self.engine.state is not State.RUNNING:
            return
        self.engine.pause()
        self.audio.playing(False)
        outer, card = self.screen_panel(.46,.51)
        card.add_widget(label("PAUSED", 35, WHITE, bold=True))
        card.add_widget(button("RESUME", self.resume_run, primary=True))
        card.add_widget(button("RESTART", self.start_run))
        card.add_widget(button("SECTOR MENU", self.show_sectors))
        self.replace_overlay("pause", outer, True)

    def resume_run(self):
        self.engine.resume()
        self.audio.playing(False)
        self.countdown.start()
        self.show_flight()

    def show_over(self):
        if not self.recorded:
            self.last_result = self.engine.result
            self.new_record = self.save_data.record_run(self.sector.name, self.engine.difficulty, self.last_result)
            self.recorded = True
            self.view.effects.start_crash()
            self.audio.playing(False)
            self.audio.effect("record" if self.new_record else "over")
        outer, card = self.screen_panel(.66,.77)
        card.spacing = dp(8)
        result = self.last_result
        card.add_widget(label("SIGNAL LOST", 30, sector_ui_accent(self.sector.accent), bold=True))
        card.add_widget(label(f"{result.score:05d}", 39, bold=True))
        card.add_widget(label(f"{result.distance:.1f} u  |  {result.turns} TURNS  |  {result.duration:.1f} s", 15))
        card.add_widget(label(f"DISTANCE {result.distance_points}  +  TURN BONUS {result.turn_points}", 13, MUTED))
        card.add_widget(label("NEW RECORD" if self.new_record else
                              f"RECORD  {self.save_data.best(self.sector.name,self.engine.difficulty):05d}",
                              17, RECORD if self.new_record else MUTED))
        if self.save_data.error:
            card.add_widget(label("Record stored for this session only", 13, MUTED))
        card.add_widget(button("RETRY", self.start_run,primary=True))
        actions = BoxLayout(spacing=dp(8))
        actions.add_widget(button("RECORDS", lambda: self.show_records(back="sectors")))
        actions.add_widget(button("SECTOR MENU", self.show_sectors))
        card.add_widget(actions)
        self.over_card = card
        self.update_crash_card()
        self.replace_overlay("over", outer, True)

    def update_crash_card(self):
        age = self.view.effects.crash_age
        alpha = min(1.,max(0.,((age if age is not None else CRASH_DURATION)-.23)/.33))
        self.over_card.opacity = alpha
        self.over_card.disabled = alpha < 1.

    def show_settings(self):
        outer, card = self.screen_panel(.83,.88)
        card.add_widget(label("FLIGHT SETTINGS", 30, WHITE, bold=True))
        card.add_widget(label("DIFFICULTY", 15, MUTED))
        row = BoxLayout(spacing=dp(5))
        for difficulty in DIFFICULTIES:
            row.add_widget(button(difficulty, lambda value=difficulty: self.set_difficulty(value),
                                  role="selected" if difficulty == self.settings["difficulty"] else "secondary"))
        card.add_widget(row)
        row = BoxLayout(spacing=dp(8))
        for key, title in (("music","MUSIC"), ("sfx","SFX"), ("fullscreen","FULLSCREEN")):
            row.add_widget(button(f"{title} {'ON' if self.settings[key] else 'OFF'}",
                                  lambda item=key: self.toggle(item),
                                  role="selected" if self.settings[key] else "secondary"))
        card.add_widget(row)
        card.add_widget(button("EFFECTS: " + ("REDUCED" if self.settings["reduced_effects"] else "FULL"),
                               lambda:self.toggle("reduced_effects"),
                               role="selected" if self.settings["reduced_effects"] else "secondary"))
        card.add_widget(label("MASTER VOLUME", 15, MUTED))
        slider = GlassSlider(min=0,max=1,value=self.settings["volume"], step=.05)
        slider.bind(value=self.volume)
        slider.bind(on_touch_up=lambda *_: self.save_data.save())
        card.add_widget(slider)
        card.add_widget(label("Top 5 scores saved locally per sector and difficulty.", 14, MUTED))
        bottom = BoxLayout(spacing=dp(10))
        bottom.add_widget(button("RESET RECORDS", self.confirm_reset, role="danger"))
        bottom.add_widget(button("BACK TO HOME", self.show_home,primary=True))
        card.add_widget(bottom)
        self.replace_overlay("settings", outer)

    def confirm_reset(self):
        layout = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        popup = Popup(title="", content=layout, size_hint=(.60,.39), separator_height=0,
                      background="", background_color=(0,0,0,0), overlay_color=(.015,.025,.055,.65))
        panel(layout, (.055,.06,.10,.90), 12)
        layout.add_widget(label("RESET CURRENT LEADERBOARDS?", 19, WHITE, bold=True))
        layout.add_widget(label("Archived legacy records will be kept.", 15, MUTED))
        buttons = BoxLayout(spacing=dp(10))
        buttons.add_widget(button("CANCEL", popup.dismiss))
        def reset():
            self.save_data.reset_current_records()
            popup.dismiss()
        buttons.add_widget(button("RESET", reset, role="danger"))
        layout.add_widget(buttons)
        popup.open()
        return popup

    def set_difficulty(self, difficulty):
        self.settings["difficulty"] = difficulty
        self.save_data.save()
        self.show_settings()

    def toggle(self, key):
        self.settings[key] = not self.settings[key]
        if key == "fullscreen":
            Window.fullscreen = "auto" if self.settings[key] else False
        elif key == "reduced_effects":
            self.view.reduced_effects = self.settings[key]
        self.audio.apply()
        self.save_data.save()
        self.show_settings()

    def volume(self, _widget, value):
        self.settings["volume"] = value
        self.audio.apply()

    def tick(self, dt):
        if self.page == "over":
            if self.view.effects.advance_crash(dt):
                self.update_crash_card()
                self.view.draw()
            return
        if self.page != "flight":
            return
        if self.countdown.waiting:
            ended = self.countdown.update(dt)
            if ended:
                self.audio.playing(True)
                self.audio.effect("start")
            self.update_hud()
            return
        self.countdown.update(dt)
        steer = int(bool(self.keys & {100, 275})) - int(bool(self.keys & {97, 113, 276}))
        if self.touch_direction:
            steer = list(self.touch_direction.values())[-1]
        self.engine.advance(dt, steer)
        if self.engine.state is State.OVER:
            self.show_over()
            return
        self.audio.set_intensity(speed_ratio(self.engine.speed,self.engine.cruise_speed))
        cue = self.view.effects.observe(self.engine.stage,self.engine.result.turns,self.engine.elapsed)
        if cue:
            self.audio.effect(cue)
        self.view.draw()
        self.update_hud()

    def key_down(self, _window, key, *_):
        if key == 27:
            if self.page == "flight":
                self.pause_run()
            elif self.page == "pause":
                self.resume_run()
            elif self.page == "records":
                self.leave_records()
            elif self.page in ("sectors","settings","profile"):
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
        self.audio.stop()
        self.event.cancel()
        self.save_data.save()
        Window.unbind(on_key_down=self.key_down, on_key_up=self.key_up, on_focus=self.on_focus)
