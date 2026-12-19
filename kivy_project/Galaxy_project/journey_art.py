"""Approved sector artwork and aspect-preserving texture coordinates."""
from pathlib import Path

BACKGROUND_DIR = Path(__file__).resolve().parent / "assets" / "backgrounds"
BACKGROUND_FILES = {
    "Joven": "joven.jpg",
    "Galaxy": "galaxy.jpg",
    "Pebble": "pebble.jpg",
    "Network": "network.jpg",
    "White Dwarf": "white-dwarf.jpg",
    "E-Fire": "e-fire.jpg",
    "Triangulo-P": "triangulo-p.jpg",
}


def background_path(sector_name):
    return BACKGROUND_DIR / BACKGROUND_FILES[sector_name]


def cover_tex_coords(image_size, view_size, coordinates=(0, 0, 1, 0, 1, 1, 0, 1)):
    """Centered cover crop, preserving aspect ratio and original UV orientation."""
    iw, ih = image_size
    vw, vh = view_size
    if min(iw, ih, vw, vh) <= 0:
        return tuple(coordinates)
    crop_w = min(1., (vw/vh)/(iw/ih))
    crop_h = min(1., (iw/ih)/(vw/vh))
    left, bottom = (1-crop_w)/2, (1-crop_h)/2
    bl, br, tr, tl = [coordinates[i:i+2] for i in range(0,8,2)]
    def uv(x, y):
        return tuple((1-y)*((1-x)*bl[i]+x*br[i]) +
                     y*((1-x)*tl[i]+x*tr[i]) for i in range(2))
    return (*uv(left,bottom), *uv(left+crop_w,bottom),
            *uv(left+crop_w,bottom+crop_h), *uv(left,bottom+crop_h))


def contain_rect(image_size, position, available_size):
    """Fit the entire image into a screen rectangle without stretching or cropping."""
    iw, ih = image_size
    x, y = position
    w, h = available_size
    if min(iw, ih, w, h) <= 0:
        return (x, y), (0., 0.)
    scale = min(w/iw, h/ih)
    width, height = iw*scale, ih*scale
    return (x+(w-width)/2, y+(h-height)/2), (width,height)
