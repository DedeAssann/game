"""Original candidate silhouettes; normalized, positive-Y-forward screen geometry.

A candidate is a set of colored triangular or quadrilateral panels, using the
sector accent for luminous details. None is automatically installed as the
active ship. Each uses the existing centered collision point.
"""
from dataclasses import dataclass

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


def draw_candidate(ship, cx, cy, scale, accent, bank=0.):
    """Draw inside a Kivy canvas context, shared by preview and future gameplay."""
    from kivy.graphics import Color, Triangle, Quad
    for color, vertices in ship.panels:
        rgba = (*accent[:3],1) if color == ACCENT else color
        Color(*rgba)
        points = tuple(v for x,y in vertices for v in (cx+scale*(x+bank*y*.18),cy+scale*y))
        (Triangle if len(vertices)==3 else Quad)(points=points)
