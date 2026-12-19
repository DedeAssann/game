"""Restrained midnight-glass UI palette, independent of flight-route colors."""

TEXT = (.94,.95,.98,1)
MUTED = (.73,.77,.84,1)
ACCENT = (.76,.73,.96,1)
RECORD = (.98,.85,.58,1)
DANGER = (.96,.69,.65,1)

GLASS = (.045,.052,.082,.66)
GLASS_EDGE = (.65,.67,.78,.48)
REFLECTION = (.85,.85,.96,1)
CONTROL = (.10,.115,.16,.74)
CONTROL_EDGE = (.62,.65,.76,.48)
PRIMARY = (.29,.265,.43,.84)
PRIMARY_EDGE = (.76,.73,.96,.78)
SELECTED = (.23,.205,.35,.82)
DANGER_FILL = (.24,.105,.115,.84)
DANGER_EDGE = (.96,.69,.65,.66)


def mix(a, b, weight):
    return tuple(x+(y-x)*weight for x,y in zip(a[:3],b[:3]))


def sector_ui_accent(rgb):
    """Preserve sector hue, but soften it for UI text and outlines."""
    return (*mix(rgb,TEXT,.44),1)


def sector_edge(rgb, alpha=.68):
    return (*mix(GLASS_EDGE,rgb,.42),alpha)


def button_palette(role="secondary", accent=None):
    if role=="danger":
        return DANGER_FILL,DANGER_EDGE,DANGER
    if role=="primary":
        return PRIMARY,PRIMARY_EDGE,TEXT
    if role=="selected":
        return SELECTED,PRIMARY_EDGE,ACCENT
    return CONTROL,sector_edge(accent,.68) if accent else CONTROL_EDGE,TEXT
