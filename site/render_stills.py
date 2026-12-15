"""Render Rawk On's SVG scenes to still PNGs (their final frame) via librsvg, for review where no
browser runs.

python3 site/render_stills.py [OUTDIR] [--dark]   (default: site/stills). Not part of the build or tests.
Each scene is wrapped with the page's CSS, light or dark, with its custom properties inlined (librsvg
honours neither light-dark() nor var()), and with the page's shared defs (the arrow, the horns).
"""

import ctypes
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import art  # noqa: E402


def page_css(dark: bool = False) -> str:
    css = (HERE / "style.css").read_text() + (HERE / "rawkon.css").read_text()
    pick = r"\2" if dark else r"\1"
    css = re.sub(r"light-dark\(\s*((?:[^,()]|\([^()]*\))+?)\s*,\s*((?:[^,()]|\([^()]*\))+?)\s*\)", pick, css)
    props = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;{}]+);", css))
    for _ in range(4):
        for name, val in props.items():
            props[name] = re.sub(r"var\((--[\w-]+)(?:,[^)]*)?\)", lambda m: props.get(m.group(1), m.group(0)), val).strip()
    for _ in range(4):
        css = re.sub(r"var\((--[\w-]+)(?:,([^)]*))?\)", lambda m: props.get(m.group(1), (m.group(2) or "").strip()), css)
    return css, props["--bg"]


def render(svg: str, out: Path, w: int, h: int, bg: str, scale: float = 1.5) -> None:
    lib, cairo = ctypes.CDLL("librsvg-2.so.2"), ctypes.CDLL("libcairo.so.2")

    class Rect(ctypes.Structure):
        _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double), ("w", ctypes.c_double), ("h", ctypes.c_double)]

    lib.rsvg_handle_new_from_data.restype = ctypes.c_void_p
    lib.rsvg_handle_new_from_data.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_void_p]
    lib.rsvg_handle_render_document.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(Rect), ctypes.c_void_p]
    cairo.cairo_image_surface_create.restype = ctypes.c_void_p
    cairo.cairo_create.restype = ctypes.c_void_p
    cairo.cairo_create.argtypes = [ctypes.c_void_p]
    cairo.cairo_surface_write_to_png.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    cairo.cairo_set_source_rgb.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_double, ctypes.c_double]
    cairo.cairo_paint.argtypes = [ctypes.c_void_p]
    data = svg.encode()
    hnd = lib.rsvg_handle_new_from_data(data, len(data), None)
    assert hnd, f"librsvg couldn't read {out.name}"
    W, H = round(w * scale), round(h * scale)
    surf = cairo.cairo_image_surface_create(0, W, H)
    cr = cairo.cairo_create(surf)
    r, g, b = (int(bg.strip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    cairo.cairo_set_source_rgb(cr, r, g, b)
    cairo.cairo_paint(cr)
    assert lib.rsvg_handle_render_document(hnd, cr, ctypes.byref(Rect(0, 0, W, H)), None)
    assert cairo.cairo_surface_write_to_png(surf, str(out).encode()) == 0


def wrap(scene: str, css: str) -> tuple[str, int, int]:
    m = re.match(r'<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"', scene)
    w, h = round(float(m.group(1))), round(float(m.group(2)))
    scene = scene.replace(">", f' xmlns:xlink="http://www.w3.org/1999/xlink"><defs>{art.DEFS_INNER}</defs><style>{css}</style>', 1)
    return scene, w, h


SCENES = {
    "hero": art.hero, "add": art.add_scene, "hour": art.hour_scene, "copy": art.copy_scene, "sync": art.sync_scene,
    "build": art.build_scene, "connect": art.connect_scene, "stations": art.stations_scene, "built": art.arch_scene,
    "road": art.road_scene,
}


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dark = "--dark" in sys.argv
    only = [a[7:] for a in sys.argv[1:] if a.startswith("--only=")]
    out = Path(args[0]) if args else HERE / "stills"
    out.mkdir(parents=True, exist_ok=True)
    css, bg = page_css(dark)
    for name, fn in SCENES.items():
        if only and name not in only[0].split(","):
            continue
        for narrow in (False, True):
            svg, w, h = wrap(fn(narrow=narrow), css)
            f = out / f"{name}{'-phone' if narrow else ''}{'-dark' if dark else ''}.png"
            render(svg, f, w, h, bg)
            print("drew", f, f"{w}x{h}")


if __name__ == "__main__":
    main()
