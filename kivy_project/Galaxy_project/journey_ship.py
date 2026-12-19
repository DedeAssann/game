"""Original spacecraft silhouettes in normalized positive-Y-forward coordinates.

Vega is the approved runtime ship. Geometry and thrust are presentation only;
the origin remains exactly the center used by the existing collision model.
The other three silhouettes are retained in the concept gallery.
"""
from dataclasses import dataclass
from math import cos, sin, radians

from journey_effects import exhaust_sparks

HULL = (.80,.86,.92,1)
LIGHT = (.96,.98,1,1)
SHADE = (.28,.36,.48,1)
DARK = (.09,.15,.23,1)
ACCENT = "accent"


@dataclass(frozen=True)
class Ship:
    name: str
    description: str
    panels: tuple


def mirrored(color, points):
    """Two symmetric panels, ordered from outer surface toward the cockpit."""
    return ((color,points),(color,tuple((-x,y) for x,y in points)))


SHIPS = (
    Ship("A — AURORA", "Slim interceptor", (
        *mirrored(SHADE,((0,.88),(-.98,-.53),(-.40,-.31))),
        *mirrored(HULL,((0,.98),(-.75,-.38),(-.31,-.27))),
        *mirrored(LIGHT,((0,.98),(-.27,-.23),(0,-.43))),
        (DARK,((0,.48),(-.14,-.07),(0,-.19),(.14,-.07))),
        (ACCENT,((0,.40),(-.08,-.06),(0,-.12),(.08,-.06))),
        *mirrored(ACCENT,((-.74,-.36),(-.48,-.31),(-.58,-.38))),
    )),
    Ship("B — VEGA", "Swept-wing explorer", (
        *mirrored(SHADE,((-.16,.44),(-1.06,-.34),(-.92,-.53),(-.31,-.36))),
        *mirrored(HULL,((-.18,.33),(-.96,-.31),(-.56,-.34),(-.28,-.48))),
        *mirrored(DARK,((-.74,-.30),(-.48,-.21),(-.32,-.44),(-.55,-.49))),
        (LIGHT,((0,.98),(-.30,-.18),(0,-.50),(.30,-.18))),
        (DARK,((0,.55),(-.14,.11),(0,-.07),(.14,.11))),
        (ACCENT,((0,.43),(-.08,.12),(0,.03),(.08,.12))),
        *mirrored(ACCENT,((-.94,-.32),(-.64,-.33),(-.83,-.40))),
    )),
    Ship("C — ORION", "Twin-engine racer", (
        *mirrored(SHADE,((-.21,.17),(-.86,.02),(-.91,-.43),(-.29,-.46))),
        *mirrored(HULL,((-.62,.64),(-.93,-.35),(-.78,-.57),(-.43,-.41))),
        *mirrored(LIGHT,((-.62,.64),(-.67,-.23),(-.43,-.41))),
        (HULL,((0,.97),(-.27,-.24),(0,-.48),(.27,-.24))),
        (LIGHT,((0,.97),(-.17,-.22),(0,-.48))),
        (DARK,((0,.50),(-.11,.02),(0,-.13),(.11,.02))),
        *mirrored(ACCENT,((-.79,-.43),(-.49,-.40),(-.56,-.53),(-.75,-.53))),
        (ACCENT,((0,.40),(-.07,.03),(0,-.07),(.07,.03))),
    )),
    Ship("D — ECLIPSE", "Blended-wing starcraft", (
        *mirrored(SHADE,((0,.90),(-.97,-.14),(-.76,-.55),(-.22,-.40))),
        *mirrored(HULL,((0,.90),(-.85,-.13),(-.65,-.42),(-.16,-.31))),
        *mirrored(DARK,((-.14,.30),(-.65,-.11),(-.42,-.33),(-.15,-.28))),
        (LIGHT,((0,.95),(-.25,.04),(0,-.46),(.25,.04))),
        (DARK,((0,.52),(-.13,.14),(0,-.09),(.13,.14))),
        (ACCENT,((0,.43),(-.07,.14),(0,.01),(.07,.14))),
        *mirrored(ACCENT,((-.85,-.13),(-.65,-.42),(-.58,-.32))),
    )),
)


VEGA = SHIPS[1]
# The two aft nacelles line up with the dark engine panels in Vega's silhouette.
VEGA_NOZZLES = ((-.43,-.45),(.43,-.45))
MAX_BANK_DEGREES = 14.


class ShipPose:
    """A shared visual pose for hull, nozzles and exhaust; origin never moves."""

    def __init__(self, cx, cy, scale, bank=0.):
        self.cx, self.cy, self.scale = cx,cy,scale
        bank = max(-1.,min(1.,bank))
        angle = radians(MAX_BANK_DEGREES*bank)
        self.c, self.s = cos(angle),sin(angle)
        self.width = 1.-.10*abs(bank)

    def point(self, x, y):
        # Clockwise tilt: the nose follows the direction of lateral motion.
        x *= self.width
        return (self.cx+self.scale*(x*self.c+y*self.s),
                self.cy+self.scale*(-x*self.s+y*self.c))

    def polygon(self, vertices):
        return tuple(v for x,y in vertices for v in self.point(x,y))


def _draw_panels(ship, pose, accent):
    from kivy.graphics import Color, Triangle, Quad
    for color, vertices in ship.panels:
        rgba = (*accent[:3],1) if color == ACCENT else color
        Color(*rgba)
        (Triangle if len(vertices)==3 else Quad)(points=pose.polygon(vertices))


def draw_candidate(ship, cx, cy, scale, accent, bank=0.):
    """Render a review silhouette with exactly the same transform as gameplay."""
    _draw_panels(ship, ShipPose(cx,cy,scale,bank), accent)


def plume_vertices(nozzle, width, length):
    """A local triangular exhaust plume rooted at an engine outlet."""
    x,y = nozzle
    return ((x-width,y),(x+width,y),(x,y-length))


def draw_vega(cx, cy, scale, accent, bank, elapsed, intensity, reduced=False):
    """Draw the approved Vega, its twin exhausts and optional particles."""
    from kivy.graphics import Color, Ellipse, Triangle, Quad

    pose = ShipPose(cx,cy,scale,bank)
    # Speed-driven thrust; a deterministic flicker keeps pause frames static.
    length = (.40+.63*intensity)*(.94+.06*sin(elapsed*38))
    for nozzle in VEGA_NOZZLES:
        if not reduced:
            Color(*accent[:3],.19)
            Triangle(points=pose.polygon(plume_vertices(nozzle,.23,length*1.22)))
        Color(*accent[:3],.72)
        Triangle(points=pose.polygon(plume_vertices(nozzle,.13,length)))
        Color(.96,.98,1,.92)
        Triangle(points=pose.polygon(plume_vertices(nozzle,.065,length*.55)))

    if not reduced:
        # Split the existing bounded particle budget between the two engines.
        for i,spark in enumerate(exhaust_sparks(elapsed,intensity,bank)):
            nx,ny = VEGA_NOZZLES[i%2]
            x,y = pose.point(nx+spark.x*.28,ny+(spark.y+.38)*.72)
            r = spark.size*scale*.72
            Color(*accent[:3],spark.alpha*.22)
            Ellipse(pos=(x-r*1.5,y-r*1.5),size=(r*3,r*3))
            Color(.91,.97,1,spark.alpha*.85)
            Ellipse(pos=(x-r*.5,y-r*.5),size=(r,r))

    # Draw the hull above the exhaust; small glowing outlets at the rear.
    _draw_panels(VEGA,pose,accent)
    for x,y in VEGA_NOZZLES:
        Color(*DARK)
        Quad(points=pose.polygon(((x-.13,y+.075),(x+.13,y+.075),
                                  (x+.10,y-.045),(x-.10,y-.045))))
        Color(*accent[:3],1)
        Quad(points=pose.polygon(((x-.085,y+.024),(x+.085,y+.024),
                                  (x+.07,y-.028),(x-.07,y-.028))))
