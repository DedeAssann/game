"""Shared translucent Kivy surfaces with a softly reflected glass highlight."""
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp

GLASS = (.025, .055, .105, .62)
GLASS_EDGE = (.52, .78, 1, .60)
_SHEEN = None
_RELOAD_SHEEN = None


def sheen_texture():
    """Procedural alpha gradient: bright upper reflection, clear lower glass."""
    global _SHEEN, _RELOAD_SHEEN
    if _SHEEN is None:
        pixels = bytearray()
        for i in range(128):
            y = 1 - i / 127
            alpha = .012 + .13 * y**3 + .04 * max(0., 1 - abs(y-.88)/.12)
            pixels.extend((255, 255, 255, int(alpha * 255)))
        _SHEEN = Texture.create(size=(1,128), colorfmt="rgba")
        buffer = bytes(pixels)
        def upload(texture):
            texture.blit_buffer(buffer, colorfmt="rgba", bufferfmt="ubyte")
        _SHEEN.add_reload_observer(upload)
        # Keep the reload callback alive for context recreation (fullscreen, etc.).
        _RELOAD_SHEEN = upload
        upload(_SHEEN)
        _SHEEN.mag_filter = "linear"
        _SHEEN.min_filter = "linear"
    return _SHEEN


def glass_surface(widget, rgba=GLASS, radius=12, stroke=GLASS_EDGE, interactive=False):
    """Rounded tinted glass, soft reflection, luminous edge and press feedback."""
    with widget.canvas.before:
        fill = Color(*rgba)
        back = RoundedRectangle(radius=[dp(radius)])
        reflection_color = Color(.72,.87,1,1)
        reflection = RoundedRectangle(texture=sheen_texture(), radius=[dp(radius)])
        edge = Color(*stroke)
        border = Line(width=1.15)

    def sync(*_):
        back.pos = reflection.pos = widget.pos
        back.size = reflection.size = widget.size
        border.rounded_rectangle = (*widget.pos, *widget.size, dp(radius))
        pressed = interactive and widget.state == "down"
        fill.rgba = (*rgba[:3], min(1., rgba[3]+.16)) if pressed else rgba
        reflection_color.a = .72 if pressed else 1.
        edge.a = min(1., stroke[3]+.25) if pressed else stroke[3]

    widget.bind(pos=sync, size=sync)
    if interactive:
        widget.bind(state=sync)
    sync()
    return widget
