"""Inline SVG art for the Rawk On site.

Every scene shows what the extension really does, with its own words: the pill labels, the
toasts, the result card, the Settings page's numbered sections and the playlist names all come from
the TypeScript through site/source.py (source.UI is checked against the code on every build). The
songs in the One song and Hour scenes are the ones the extension's own demo art uses; the Spotify
playlist in the Copy and Sync scenes is made up.

Real objects keep fixed colours in both themes (site/rawkon.css, scoped under .art): the radio
playlist page is a light web page, the web player is a dark one, the pill is the extension's own
near-black pill with the horns, red when it's done, and the toasts are the extension's own colours.
No service's logo or brand art appears anywhere: TIDAL, Spotify and The Current are named in text
only. Labels, lanes and marks ride the page's theme.

Motion rule, from the ry-ops family: every scene moves once, when it scrolls into view, then holds
still. One shared timeline per scene: every SMIL animation waits with begin="indefinite", site.js
starts them all at once, and the choreography lives in each animation's keyTimes. Each element's
base attributes are its final frame, so reduced motion, "Pause motion", no JavaScript, print and the
still render all show the finished picture. The tutorial scenes also carry their steps (STEPS), so
site.js can seek a scene to any step and light the step that's playing.
"""

from __future__ import annotations

import base64
import re
from html import escape
from pathlib import Path

import source as S

HERE = Path(__file__).parent

# --- ry-ops mark and small icons (shared with every ry-ops site) ----------------------------------

RYOPS_PATH = re.search(r' d="([^"]+)"', (HERE / "ry-ops.svg").read_text()).group(1)
RYOPS_BOX = "0 0 163.493 180.469"


def ryops(cls: str = "mark", title: str = "") -> str:
    label = f'role="img" aria-label="{escape(title)}"' if title else 'aria-hidden="true"'
    return f'<svg class="{cls}" viewBox="{RYOPS_BOX}" {label} focusable="false"><path fill="currentColor" d="{RYOPS_PATH}"/></svg>'


SUN = (
    '<svg class="sun ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/>'
    '<path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>'
)
MOON = '<svg class="moon ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>'
STAR = (
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.5 9.7l5.9-.9z"/></svg>'
)
DOWN = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/></svg>'
PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M8 5.5v13l10-6.5z"/></svg>'
HEART = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 '
         '19 10c0 5.6-7 10-7 10z"/></svg>')

# The extension's own horns (src/assets/metal-hand.png, black line art), as a data: URI. One copy
# lives in DEFS; every scene <use>s it, white (the pill) or in the page's ink (line art).
HORNS_URI = "data:image/png;base64," + base64.b64encode(S.icon_png()).decode()
C = S.ui_colours()
PILL = "#111111"          # rgba(17,17,17,.92) on the light page
DONE, DUPE, OK, INFO = C["done"], C["dupe"], C["ok"], C["info"]


_OPA = re.compile(r'<(?!animate)(\w+)((?:\s[^<>]*?)?)(\s*)(?<!/)>(<animate begin="indefinite" attributeName="opacity" values="([^"]*)")')


def settle(body: str) -> str:
    """Give every element whose first child animates its opacity that animation's last value as its
    own opacity, so the markup at rest is the final frame (the motion rule), wherever it was built."""
    def fix(m: re.Match) -> str:
        tag, attrs, sp, anim, vals = m.groups()
        last = vals.split(";")[-1]
        attrs = re.sub(r'\sopacity="[^"]*"', "", attrs)
        return f'<{tag}{attrs} opacity="{last}"{sp}>{anim}'
    return _OPA.sub(fix, body)


def svg(w: float, h: float, cls: str, tid: str, title: str, desc: str, body: str) -> str:
    body = settle(body)
    return (
        f'<svg class="art {cls}" viewBox="0 0 {w:g} {h:g}" role="img" aria-labelledby="{tid}-t {tid}-d" '
        f'xmlns="http://www.w3.org/2000/svg"><title id="{tid}-t">{escape(title)}</title>'
        f'<desc id="{tid}-d">{escape(desc)}</desc>{body}</svg>'
    )


DEFS_INNER = (
    '<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
    '<path d="M1 1.5L8.5 5L1 8.5" fill="none" stroke="context-stroke" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>'
    '<filter id="rk-white" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 1 0"/></filter>'
    f'<symbol id="rk-horns" viewBox="0 0 200 200"><image href="{HORNS_URI}" width="200" height="200" filter="url(#rk-white)"/></symbol>'
    f'<symbol id="rk-horns-ink" viewBox="0 0 200 200"><image href="{HORNS_URI}" width="200" height="200"/></symbol>'
    '<linearGradient id="rk-cover" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4a4a56"/><stop offset="1" stop-color="#26262c"/></linearGradient>'
    '<clipPath id="rk-rows"><rect x="0" y="0" width="2000" height="10"/></clipPath>'
)
DEFS = f'<svg class="defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>{DEFS_INNER}</defs></svg>'


# --- One shared timeline -------------------------------------------------------------------------

def _k(t: float) -> str:
    return f"{min(max(t, 0), 1):.4f}".rstrip("0").rstrip(".") or "0"


def at(attr: str, frames: list[tuple[float, str]], dur: str, *, ease: bool = False, tag: str = "animate", extra: str = "") -> str:
    """A step on a scene's single timeline: frames are (time 0..1, value); the first frame is
    pinned at 0 and the last held to 1. Between frames it moves linearly, or eased with ease."""
    if frames[0][0] > 0:
        frames = [(0.0, frames[0][1])] + frames
    if frames[-1][0] < 1:
        frames = frames + [(1.0, frames[-1][1])]
    kt = ";".join(_k(t) for t, _ in frames)
    vals = ";".join(v for _, v in frames)
    n = len(frames) - 1
    mode = (f'calcMode="spline" keySplines="{";".join(["0.35 0 0.25 1"] * n)}"' if ease else 'calcMode="linear"')
    return (f'<{tag} begin="indefinite" attributeName="{attr}" values="{vals}" keyTimes="{kt}" '
            f'dur="{dur}" {mode} fill="freeze" {extra}/>')


def move(frames: list[tuple[float, float, float]], dur: str) -> str:
    """A translate on the timeline: (time, dx, dy); the last frame should be 0 0, the base."""
    return at("transform", [(t, f"{x:g} {y:g}") for t, x, y in frames], dur, ease=True,
              tag="animateTransform", extra='type="translate"')


def show(t: float, dur: str, *, fade: float = 0.012) -> str:
    """Hidden until t, then shown: the base (final) frame is opacity 1."""
    return at("opacity", [(0, "0"), (t, "0"), (t + fade, "1")], dur)


def hide(t: float, dur: str, *, fade: float = 0.012) -> str:
    """Shown until t, then gone: the base (final) frame is opacity 0."""
    return at("opacity", [(0, "1"), (t, "1"), (t + fade, "0")], dur)


def blink(t0: float, t1: float, dur: str, *, fade: float = 0.004) -> str:
    """Shown only between t0 and t1: the base (final) frame is opacity 0."""
    if t0 <= 0:
        return at("opacity", [(0, "1"), (t1, "1"), (t1 + fade, "0")], dur)
    return at("opacity", [(0, "0"), (t0, "0"), (t0 + fade, "1"), (t1, "1"), (t1 + fade, "0")], dur)


def rise(t: float, dur: str, dy: float = 10) -> str:
    """Fade in and settle up by dy at t."""
    return show(t, dur, fade=0.03) + move([(0, 0, dy), (t, 0, dy), (t + 0.04, 0, 0)], dur)


def draw(t0: float, t1: float, dur: str, length: float = 1000) -> str:
    """A stroke that draws itself between t0 and t1 (the path carries pathLength)."""
    return at("stroke-dashoffset", [(0, f"{length:g}"), (t0, f"{length:g}"), (t1, "0")], dur)


def ripple(x: float, y: float, t: float, dur: str, *, r0: float = 3, r1: float = 18, span: float = 0.07, cls: str = "ripple") -> str:
    """A click: a ring that grows and fades from t. Hidden in the final frame."""
    return (f'<circle class="{cls}" cx="{x:g}" cy="{y:g}" r="{r1:g}" opacity="0">'
            + at("r", [(0, f"{r0:g}"), (t, f"{r0:g}"), (t + span, f"{r1:g}")], dur)
            + at("opacity", [(0, "0"), (t, "0"), (t + 0.004, "1"), (t + span, "0")], dur)
            + "</circle>")


def pulse(d: str, t0: float, t1: float, dur: str, *, r: float = 5, cls: str = "pulse") -> str:
    """One dot that runs path d from t0 to t1, then goes."""
    return (f'<circle class="{cls}" r="{r:g}" opacity="0">{blink(t0, t1, dur)}'
            f'<animateMotion begin="indefinite" dur="{dur}" path="{d}" keyPoints="0;0;1;1" '
            f'keyTimes="0;{_k(t0)};{_k(t1)};1" calcMode="linear" fill="freeze"/></circle>')


def ticks(items: list[tuple[float, str, str]], y: float, x0: float, x1: float, dur: str) -> str:
    """A baseline of steps that light in turn: (time, value, label)."""
    n = len(items)
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    out = [f'<path class="tickline" d="M{x0:g} {y:g}H{x1:g}"/>',
           f'<path class="tickfill" d="M{x0:g} {y:g}H{x1:g}" pathLength="1000" stroke-dasharray="1000">'
           f'{draw(items[0][0], items[-1][0], dur)}</path>']
    for (t, val, label), x in zip(items, xs):
        anchor = "start" if x == x0 else "end" if x == x1 else "middle"
        out.append(
            f'<circle class="tickring" cx="{x:g}" cy="{y:g}" r="7"/>'
            f'<circle class="tickdot" cx="{x:g}" cy="{y:g}" r="4">{show(t, dur)}</circle>'
            f'<text class="tickval" x="{x:g}" y="{y - 16:g}" text-anchor="{anchor}">{show(t, dur)}{escape(val)}</text>'
            f'<text class="ticklabel" x="{x:g}" y="{y + 25:g}" text-anchor="{anchor}">{escape(label)}</text>')
    return "".join(out)


def mtext(x: float, y: float, cls: str, s: str, anim: str = "", anchor: str = "start") -> str:
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text class="{cls}" x="{x:g}" y="{y:g}"{a}>{anim}{escape(s)}</text>'


def _nb(s: str) -> str:
    """Keep a run's leading and trailing space when it sits beside another run."""
    return re.sub(r"^ | $", "\u00a0", s)


def rich(x: float, y: float, cls: str, parts: list[tuple[str, bool]], anchor: str = "start") -> str:
    """Text with bold runs, like the toasts' <strong>."""
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    spans = "".join(f'<tspan{" class=" + chr(34) + "b" + chr(34) if b else ""}>{escape(_nb(s))}</tspan>' for s, b in parts)
    return f'<text class="{cls}" x="{x:g}" y="{y:g}"{a} xml:space="preserve">{spans}</text>'


# --- The extension's own pieces ------------------------------------------------------------------

def horns(x: float, y: float, s: float, *, ink: bool = False) -> str:
    sym = "rk-horns-ink" if ink else "rk-horns"
    return f'<use href="#{sym}" x="{x:g}" y="{y:g}" width="{s:g}" height="{s:g}"/>'


def spinner(cx: float, cy: float, r: float, t0: float, t1: float, dur: str) -> str:
    turns = max(1, round((t1 - t0) * 40))
    return (f'<g opacity="0">{blink(t0, t1, dur)}<g transform="translate({cx:g} {cy:g})"><g>'
            + at("transform", [(0, "0"), (t0, "0"), (t1, str(360 * turns))], dur, tag="animateTransform", extra='type="rotate"')
            + f'<circle class="spinr" r="{r:g}"/><path class="spin" d="M0 {-r:g}A{r:g} {r:g} 0 0 1 {r:g} 0"/></g></g></g>')


def pill(x: float, y: float, states: list[tuple[float, str, str]], dur: str, *, w: float, h: float = 32,
         appear: float | None = None, kind_fill: dict | None = None) -> str:
    """The extension's pill: horns and a word. states are (time, label, kind), kind one of
    '' (dark), 'spin' (dark, spinner in place of the horns), 'done' (red), 'dupe' (grey).
    The last state is the base (final) frame."""
    fills = {"": PILL, "spin": PILL, "done": DONE, "dupe": DUPE}
    if kind_fill:
        fills.update(kind_fill)
    frames = []
    for i, (t, _, kind) in enumerate(states):
        if i:
            frames.append((t, fills[states[i - 1][2]]))
        frames.append((t + (0.001 if i else 0), fills[kind]))
    last = fills[states[-1][2]]
    s = h - 10
    ix, iy = x + 6, y + 5
    labels = []
    for i, (t, label, kind) in enumerate(states):
        t_end = states[i + 1][0] if i + 1 < len(states) else None
        anim = show(t, dur, fade=0.004) if t_end is None and t > 0 else "" if t_end is None else blink(t, t_end, dur)
        op = "" if t_end is None else ' opacity="0"'
        labels.append(f'<text class="pilltxt" x="{x + s + 12:g}" y="{y + h / 2 + 5:g}"{op}>{anim}{escape(label)}</text>')
    icon_frames = []
    for i, (t, _, kind) in enumerate(states):
        if i:
            icon_frames.append((t, "1" if states[i - 1][2] != "spin" else "0"))
        icon_frames.append((t + (0.001 if i else 0), "0" if kind == "spin" else "1"))
    spins = []
    for i, (t, _, kind) in enumerate(states):
        if kind == "spin":
            t_end = states[i + 1][0] if i + 1 < len(states) else 1
            spins.append(spinner(ix + s / 2, iy + s / 2, s * 0.32, t, t_end, dur))
    show_g = show(appear, dur, fade=0.03) if appear else ""
    return (f'<g class="pill">{show_g}'
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{h / 2:g}" fill="{last}" stroke="#ffffff" stroke-opacity=".22">'
            + (at("fill", frames, dur) if len(states) > 1 else "") + "</rect>"
            + f'<g>{at("opacity", icon_frames, dur) if len(states) > 1 else ""}{horns(ix, iy, s)}</g>'
            + "".join(spins) + "".join(labels) + "</g>")


def toast(x: float, y: float, w: float, parts: list[tuple[str, bool]], fill: str, t: float, dur: str, *, h: float = 38,
          until: float | None = None) -> str:
    anim = rise(t, dur, 12) if until is None else (blink(t, until, dur, fade=0.02) + move([(0, 0, 12), (t, 0, 12), (t + 0.04, 0, 0)], dur))
    op = ' opacity="0"' if until is not None else ""
    return (f'<g class="toast"{op}>{anim}<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="9" fill="{fill}"/>'
            + rich(x + 14, y + h / 2 + 5, "toasttxt", parts) + "</g>")


CURSOR_D = "M0 0L0 18L4.6 13.8L7.6 20.6L10.4 19.4L7.4 12.8L13.2 12.8Z"


def cursor(path: list[tuple[float, float, float]], dur: str) -> str:
    """The pointer: path is (time, x, y) waypoints in the scene; it ends on the last one."""
    fx, fy = path[-1][1], path[-1][2]
    frames = [(t, x - fx, y - fy) for t, x, y in path]
    return (f'<g transform="translate({fx:g} {fy:g})"><g>{move(frames, dur)}'
            f'<path class="cursor" d="{CURSOR_D}"/></g></g>')


def browser(x: float, y: float, w: float, h: float, url: str, *, dark: bool = False) -> str:
    cls = "win dark" if dark else "win"
    return (f'<g class="{cls}"><rect class="winshadow" x="{x + 4:g}" y="{y + 8:g}" width="{w:g}" height="{h:g}" rx="12"/>'
            f'<rect class="winbody" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12"/>'
            f'<path class="winbar" d="M{x:g} {y + 12:g}a12 12 0 0 1 12 -12h{w - 24:g}a12 12 0 0 1 12 12v22h-{w:g}z"/>'
            f'<circle class="windot" cx="{x + 16:g}" cy="{y + 17:g}" r="4"/><circle class="windot" cx="{x + 29:g}" cy="{y + 17:g}" r="4"/>'
            f'<circle class="windot" cx="{x + 42:g}" cy="{y + 17:g}" r="4"/>'
            f'<rect class="winurl" x="{x + 58:g}" y="{y + 7:g}" width="{w - 70:g}" height="20" rx="10"/>'
            f'<text class="winurlt" x="{x + 70:g}" y="{y + 21:g}">{escape(url)}</text></g>')


# --- The songs -----------------------------------------------------------------------------------

DATE = "2026-10-05"                       # the date the extension's own demo art uses
STATION = "The Current"
SONG = ("Float On", "Modest Mouse", "Good News for People Who Love Bad News", "10:01 am")
SONG2 = ("Never Be Like You", "Flume", "Skin", "9:14 am")
SONG3 = ("Dry Spell", "Kacey Musgraves", "Deeper Well", "9:58 am")
HOUR = "9 AM–10 AM"
HOUR_ROWS = [("Dry Spell", "Kacey Musgraves"), ("Palm Readers", "Palmyra"), ("I Don't Understand", "MT Jones"),
             ("My Dad", "Paul Westerberg")]
HOUR_TOTAL, HOUR_ADDED = 14, 12
MIX = "Road Trip Mix"                     # a made-up Spotify playlist
MIX_ROWS = [("Northern Lights", "The Lake Effect", "3:41"), ("Paper Planes Home", "Junebug Radio", "3:12"),
            ("Slow Coast", "Harbor Lights", "4:05"), ("Static Hearts", "Dial Tone Club", "2:58"),
            ("Wildflower Road", "Prairie Static", "3:33"), ("Late Bloomer", "The Overpass", "3:47"),
            ("Cassette Summer", "Velvet Arcade", "3:20"), ("Long Way Round", "North Shore Hum", "4:12")]
MIX_TOTAL, MIX_ADDED = 40, 38
MIX_MISSES = [(17, "Prairie Static", "Wildflower Road (Demo)"), (33, "Dial Tone Club", "Static Hearts (Live)")]
MIX_NEW = [("Ferris Wheel", "Junebug Radio", "3:28"), ("Night Ferry", "The Lake Effect", "4:01"),
           ("Gold Hour", "Velvet Arcade", "3:15")]


def card(x: float, y: float, w: float, song: tuple[str, str, str, str], *, h: float = 78) -> str:
    title, artist, album, when = song
    return (f'<g class="card"><rect class="cardbg" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="8"/>'
            f'<rect class="cover" x="{x + 10:g}" y="{y + 10:g}" width="{h - 20:g}" height="{h - 20:g}" rx="4"/>'
            f'<path class="coverdisc" d="M{x + 10 + (h - 20) / 2:g} {y + 22:g}a{(h - 44) / 2:g} {(h - 44) / 2:g} 0 1 0 .01 0"/>'
            + mtext(x + h + 2, y + 20, "pgtime", when)
            + mtext(x + h + 2, y + 39, "pgtitle", title)
            + mtext(x + h + 2, y + 56, "pgartist", artist)
            + mtext(x + h + 2, y + 71, "pgalbum", album)
            + "</g>")


def plist(x: float, y: float, w: float, name: str, rows: list[tuple[str, str]], new: list[tuple[str, str, float]],
          dur: str, *, where: str = "On TIDAL", more: tuple[str, float] | None = None, narrow: bool = False) -> str:
    """A playlist on the music service: existing rows, then rows that arrive on the timeline."""
    n = len(rows) + len(new) + (1 if more else 0)
    p, a, b, c = (42, 14, 33, 30) if narrow else (34, 11, 24, 24)
    h = 64 + p * n
    out = [f'<g class="plist"><rect class="plbg" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12"/>',
           mtext(x + 16, y + 24, "plwhere", where.upper()),
           mtext(x + 16, y + 46, "plname", name)]
    yy = y + 64
    for title, artist in rows:
        out.append(f'<g class="plrow"><rect class="plcov" x="{x + 16:g}" y="{yy:g}" width="{c}" height="{c}" rx="3"/>'
                   + mtext(x + 26 + c, yy + a, "pltitle", title) + mtext(x + 26 + c, yy + b, "plartist", artist) + "</g>")
        yy += p
    for title, artist, t in new:
        out.append(f'<g class="plrow new">{rise(t, dur, 8)}<rect class="plcov new" x="{x + 16:g}" y="{yy:g}" width="{c}" height="{c}" rx="3"/>'
                   + mtext(x + 26 + c, yy + a, "pltitle", title) + mtext(x + 26 + c, yy + b, "plartist", artist)
                   + f'<circle class="plnew" cx="{x + w - 20:g}" cy="{yy + c / 2:g}" r="4"/></g>')
        yy += p
    if more:
        out.append(f'<g>{rise(more[1], dur, 8)}' + mtext(x + 26 + c, yy + 16, "plmore", more[0]) + "</g>")
    out.append("</g>")
    return "".join(out)


def plist_height(n: int, narrow: bool = False) -> float:
    return 64 + (42 if narrow else 34) * n


# --- Hero: on air, one click, in your playlist ---------------------------------------------------

HERO_T = "7.2s"
H_ON, H_PILL, H_CLICK, H_MATCH, H_FLY, H_IN = 0.08, 0.26, 0.36, 0.56, 0.6, 0.74
HERO_DESC = (f"A radio plays {SONG[0]} by {SONG[1]}. The song's card on The Current's playlist page shows the horns "
             f"Add button; a click turns it to Adding…, then Added ✓ in red, and the song lands at the end of the daily "
             f"playlist {S.daily_name(STATION, DATE)} on TIDAL.")


def hero(*, narrow: bool = False) -> str:
    t = HERO_T
    if narrow:
        w, h = 440, 760
        rx, ry = 130, 40                         # radio
        cx, cy, cw = 30, 196, 380                # song card
        px, py, pw = 50, 372, 340                # playlist
        fly = f"M220 {cy + 136} C 220 {cy + 150} 220 {py - 26} 220 {py - 6}"
        waves = (rx + 80, ry + 52)
        tk = ticks([(H_ON, "on air", "it plays"), (H_CLICK, "Add", "you click"), (H_IN, "filed", "today's playlist")],
                   708, 40, 400, t)
    else:
        w, h = 1040, 470
        rx, ry = 40, 116
        cx, cy, cw = 300, 120, 400
        px, py, pw = 760, 52, 250
        fly = f"M{cx + cw - 10} {cy + 40} C 730 150 740 220 {px + 26} {py + 218}"
        waves = (rx + 160, ry + 50)
        tk = ticks([(H_ON, "on air", "the song plays"), (H_PILL, "hover", "the horns appear"), (H_CLICK, "Add", "you click"),
                    (H_MATCH, "matched", "title + artist + album"), (H_IN, "filed", "in today's playlist")], 418, 40, 1000, t)
    # a plain line-art radio, its waves drawn in turn
    radio = (f'<g class="lineart"><path d="M{rx + 26} {ry}L{rx + 70} {ry - 30}" pathLength="1000" stroke-dasharray="1000">{draw(0, H_ON, t)}</path>'
             f'<path d="M{rx + 14} {ry}h122a14 14 0 0 1 14 14v68a14 14 0 0 1 -14 14h-122a14 14 0 0 1 -14 -14v-68a14 14 0 0 1 14 -14z" pathLength="1000" stroke-dasharray="1000">{draw(0, H_ON, t)}</path>'
             f'<circle cx="{rx + 44}" cy="{ry + 48}" r="26"/><circle cx="{rx + 44}" cy="{ry + 48}" r="9"/>'
             f'<path d="M{rx + 86} {ry + 30}h44M{rx + 86} {ry + 46}h44M{rx + 86} {ry + 62}h30"/>'
             f'<circle class="dial" cx="{rx + 126}" cy="{ry + 70}" r="7"/></g>')
    wx, wy = waves
    wv = "".join(
        f'<path class="wave" d="M{wx + 6 + 12 * i} {wy - 18 - 8 * i}a{22 + 12 * i} {22 + 12 * i} 0 0 1 0 {36 + 16 * i}" '
        f'pathLength="1000" stroke-dasharray="1000">{draw(H_ON + 0.04 * i, H_ON + 0.04 * i + 0.08, t)}</path>'
        for i in range(3)) if not narrow else "".join(
        f'<path class="wave" d="M{rx + 160 + 12 * i} {ry + 30 - 8 * i}a{22 + 12 * i} {22 + 12 * i} 0 0 1 0 {36 + 16 * i}" '
        f'pathLength="1000" stroke-dasharray="1000">{draw(H_ON + 0.04 * i, H_ON + 0.04 * i + 0.08, t)}</path>'
        for i in range(3))
    onair = mtext(rx + 75, ry + 128, "cap", f"{STATION} · on air", anchor="middle")
    # the song's card, and the pill on it
    pw_ = 150
    ppx, ppy = cx + cw - pw_ - 10, cy + 10
    pl = pill(ppx, ppy, [(0, "Add", ""), (H_CLICK, "Adding…", "spin"), (H_MATCH, "Added ✓", "done")], t, w=pw_, appear=H_PILL)
    cur = cursor([(0, cx + cw + 60, cy + 150), (H_PILL - 0.06, cx + cw - 120, cy + 60), (H_PILL + 0.02, ppx + 60, ppy + 20),
                  (H_MATCH + 0.04, ppx + 60, ppy + 20), (H_MATCH + 0.1, ppx + pw_ - 8, ppy + 44)], t)
    name = S.daily_name(STATION, DATE)
    rows = [("Never Be Like You", "Flume"), ("Dry Spell", "Kacey Musgraves"), ("Palm Readers", "Palmyra"),
            ("My Dad", "Paul Westerberg")]
    if narrow:
        rows = rows[:3]
    pls = plist(px, py, pw, name, rows, [(SONG[0], SONG[1], H_IN)], t, narrow=narrow)
    flow = (f'<path class="flow" d="{fly}" pathLength="1000" stroke-dasharray="1000" marker-end="url(#arrow)">'
            f'{draw(H_FLY, H_IN, t)}</path>' + pulse(fly, H_FLY, H_IN, t, r=6))
    ts = toast(cx, cy + 96, cw, [("Added ", False), (SONG[0], True), (" to TIDAL · 0.7s", False)], OK, H_MATCH + 0.02, t)
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + radio + wv + onair
            + card(cx, cy, cw, SONG) + ts + flow + pls + pl
            + ripple(ppx + 60, ppy + 16, H_CLICK, t, cls="ripple red")
            + cur + tk)
    title = f"One click files {SONG[0]} in today's playlist"
    return svg(w, h, "hero " + ("narrow" if narrow else "wide"), "heron" if narrow else "herow", title, HERO_DESC, body)


# --- Tutorial: add one song ----------------------------------------------------------------------

ADD_T = "9s"
A_HOVER, A_CLICK, A_DONE, A_DUPE_HOVER, A_DUPE = 0.1, 0.24, 0.42, 0.62, 0.72
STEPS: dict[str, tuple[float, list[tuple[float, str]]]] = {}
STEPS["add"] = (9.0, [
    (0.0, "Open a playlist page on The Current and hover a song."),
    (A_HOVER, "The horns Add button appears on the card."),
    (A_CLICK, "Click Add. It reads Adding… while it searches."),
    (A_DONE, "It turns red, Added ✓, and the toast names the song it matched."),
    (A_DUPE_HOVER, "Add a song that's already in today's playlist…"),
    (A_DUPE, "…and it says Already, so nothing is added twice."),
])
ADD_DESC = (f"On The Current's playlist page, the pointer hovers {SONG[0]}; the Add button appears; a click shows "
            f"Adding…, then Added ✓ in red and a red toast, Added {SONG[0]} to TIDAL · 0.7s. Then a click on "
            f"{SONG3[0]}, already in today's playlist, turns its button grey, Already, with a grey toast.")


def add_scene(*, narrow: bool = False) -> str:
    t = ADD_T
    if narrow:
        w, h = 440, 790
        bx, by, bw, bh = 16, 16, 408, 470
        lx, ly, lw = 36, 520, 368
    else:
        w, h = 1040, 520
        bx, by, bw, bh = 24, 24, 600, 470
        lx, ly, lw = 664, 60, 352
    url = "thecurrent.org/playlist/the-current"
    cw = bw - 40
    c1y, c2y, c3y = by + 96, by + 186, by + 276
    page = (browser(bx, by, bw, bh, url)
            + mtext(bx + 20, by + 66, "pghead", "Playlist") + mtext(bx + bw - 20, by + 66, "pgdate", "Mon, Oct 5", anchor="end")
            + card(bx + 20, c1y, cw, SONG) + card(bx + 20, c2y, cw, SONG2) + card(bx + 20, c3y, cw, SONG3))
    pw_ = 132
    p1x = bx + 20 + cw - pw_ - 8
    p1 = pill(p1x, c1y + 8, [(0, "Add", ""), (A_CLICK, "Adding…", "spin"), (A_DONE, "Added ✓", "done")], t, w=pw_, appear=A_HOVER)
    p3 = pill(p1x, c3y + 8, [(0, "Add", ""), (A_DUPE, "Already", "dupe")], t, w=pw_, appear=A_DUPE_HOVER)
    tw = bw - 40
    t1 = toast(bx + 20, by + bh - 96, tw, [("Added ", False), (SONG[0], True), (" to TIDAL · 0.7s", False)], OK, A_DONE, t,
               until=A_DUPE)
    t2 = toast(bx + 20, by + bh - 52, tw, [("Already in today’s playlist: ", False), (SONG3[0], True)], INFO, A_DUPE, t)
    cur = cursor([(0, bx + bw - 60, by + bh - 20), (A_HOVER - 0.04, bx + cw - 160, c1y + 40),
                  (A_HOVER + 0.04, p1x + 50, c1y + 26), (A_DONE + 0.06, p1x + 50, c1y + 26),
                  (A_DUPE_HOVER - 0.02, bx + cw - 160, c3y + 40), (A_DUPE_HOVER + 0.04, p1x + 50, c3y + 26),
                  (A_DUPE + 0.06, p1x + 50, c3y + 26), (A_DUPE + 0.12, p1x + pw_ - 10, c3y + 52)], t)
    name = S.daily_name(STATION, DATE)
    pls = plist(lx, ly, lw, name, [(SONG2[0], SONG2[1]), (SONG3[0], SONG3[1])], [(SONG[0], SONG[1], A_DONE + 0.02)], t, narrow=narrow)
    note = mtext(lx + lw / 2, ly + plist_height(3, narrow) + 32, "cap", f"{SONG3[0]} was added earlier, so it isn't added again",
                 anchor="middle")
    note = f'<g>{show(A_DUPE + 0.02, t)}{note}</g>'
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + page + p1 + p3 + t1 + t2 + pls + note
            + ripple(p1x + 56, c1y + 24, A_CLICK, t, cls="ripple red") + ripple(p1x + 56, c3y + 24, A_DUPE, t, cls="ripple red")
            + cur)
    return svg(w, h, "narrow" if narrow else "wide", "addn" if narrow else "addw",
               "Add one song from The Current", ADD_DESC, body)


# --- Tutorial: add a whole hour ------------------------------------------------------------------

HOUR_T = "9s"
R_CLICK, R_DONE = 0.2, 0.62
STEPS["hour"] = (9.0, [
    (0.0, f"Find the hour you want. Each hour's header has an Add hour button, always showing."),
    (R_CLICK, f"Click Add hour. It reads Adding 0/{HOUR_TOTAL}… while every song in the hour is matched."),
    (R_CLICK + 0.1, "The songs land, in order, in a playlist of their own for that hour."),
    (R_DONE, f"It reads Added {HOUR_ADDED}/{HOUR_TOTAL}; the toast says what was already there or not found."),
])
HOUR_DESC = (f"The {HOUR} header on The Current's playlist page has an Add hour button. A click shows Adding 0/{HOUR_TOTAL}…, "
             f"and the hour's songs arrive in a playlist named {S.hour_name(STATION, DATE, HOUR)}. The button ends on "
             f"Added {HOUR_ADDED}/{HOUR_TOTAL}, with a toast: Added {HOUR_ADDED} of {HOUR_TOTAL} from {HOUR} · 2 not found.")


def hour_scene(*, narrow: bool = False) -> str:
    t = HOUR_T
    if narrow:
        w, h = 440, 810
        bx, by, bw, bh = 16, 16, 408, 440
        lx, ly, lw = 36, 490, 368
    else:
        w, h = 1040, 520
        bx, by, bw, bh = 24, 24, 600, 470
        lx, ly, lw = 664, 44, 352
    url = "thecurrent.org/playlist/the-current"
    head_y = by + 74
    pw_ = 150
    hpx = bx + 150
    page = [browser(bx, by, bw, bh, url), mtext(bx + 20, head_y, "pghour", HOUR)]
    yy = head_y + 22
    for i, (title, artist) in enumerate(HOUR_ROWS):
        page.append(f'<g><rect class="cardbg" x="{bx + 20}" y="{yy}" width="{bw - 40}" height="50" rx="7"/>'
                    f'<rect class="cover" x="{bx + 28}" y="{yy + 8}" width="34" height="34" rx="3"/>'
                    + mtext(bx + 74, yy + 22, "pgtitle sm", title) + mtext(bx + 74, yy + 39, "pgartist", artist)
                    + "</g>")
        yy += 58
    page.append(mtext(bx + 74, yy + 18, "pgalbum", f"+ {HOUR_TOTAL - len(HOUR_ROWS)} more…"))
    hp = pill(hpx, head_y - 22, [(0, "Add hour", ""), (R_CLICK, f"Adding 0/{HOUR_TOTAL}…", "spin"),
                                 (R_DONE, f"Added {HOUR_ADDED}/{HOUR_TOTAL}", "done")], t, w=pw_ + 20, h=30)
    tw = bw - 40
    tail = f" from {HOUR} · 2 not found" + ("" if narrow else " · 6.3s")
    ts = toast(bx + 20, by + bh - 56, tw, [("Added ", False), (f"{HOUR_ADDED} of {HOUR_TOTAL}", True), (tail, False)],
               OK, R_DONE + 0.02, t)
    cur = cursor([(0, bx + bw - 80, by + bh - 40), (R_CLICK - 0.08, hpx + 70, head_y - 6), (R_CLICK + 0.06, hpx + 70, head_y - 6),
                  (R_CLICK + 0.14, hpx + pw_ + 30, head_y + 14)], t)
    name = S.hour_name(STATION, DATE, HOUR)
    arr = [(title, artist, R_CLICK + 0.08 + 0.06 * i) for i, (title, artist) in enumerate(HOUR_ROWS)]
    pls = plist(lx, ly, lw, name, [], arr, t, more=(f"+ {HOUR_ADDED - len(HOUR_ROWS)} more", R_DONE - 0.04), narrow=narrow)
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + "".join(page) + hp + ts + pls
            + ripple(hpx + 80, head_y - 7, R_CLICK, t, cls="ripple red") + cur)
    return svg(w, h, "narrow" if narrow else "wide", "hourn" if narrow else "hourw",
               "Add a whole hour at once", HOUR_DESC, body)


# --- Tutorial: copy a Spotify playlist to TIDAL --------------------------------------------------

COPY_T = "11s"
P_CLICK, P_READ, P_MATCH, P_ADD, P_DONE = 0.14, 0.16, 0.42, 0.62, 0.74
STEPS["copy"] = (11.0, [
    (0.0, "Connect TIDAL once, then open any playlist on open.spotify.com."),
    (0.07, "Click Copy to TIDAL, next to the Play button."),
    (P_READ, "Reading: it scrolls the list from the top and collects every song."),
    (P_MATCH, "Matching: each song is matched on TIDAL by title, artist, album and length."),
    (P_ADD, "Adding: a new, unlisted TIDAL playlist with the same name, in the same order."),
    (P_DONE, "The card says how many were copied and lists the misses, with Copy missing list."),
])
COPY_DESC = (f"On a Spotify playlist page, {MIX}, 40 songs, the Copy to TIDAL button is clicked. It reads the songs as the "
             f"list scrolls (Reading 40/40…), matches them (Matching 40/40…), adds them (Adding 38/38…), then reads "
             f"Copied {MIX_ADDED}/{MIX_TOTAL}. A card says {MIX_ADDED} of {MIX_TOTAL} songs copied to {MIX}, 2 not found "
             f"on TIDAL, and lists the two misses with a Copy missing list button. The new playlist appears on TIDAL.")


def player(x: float, y: float, w: float, h: float, rows: list[tuple[str, str, str]], *, scroll: tuple[float, float] | None,
           dur: str, count: int, hilite: list[int] | None = None, new_t: float | None = None,
           tag: str = "") -> tuple[str, float, float]:
    """A dark web player showing a playlist. Returns the markup and where the button row sits."""
    out = [browser(x, y, w, h, "open.spotify.com/playlist/…", dark=True)]
    hx, hy = x + 20, y + 52
    out.append(f'<rect x="{hx}" y="{hy}" width="92" height="92" rx="6" fill="url(#rk-cover)"/>'
               f'<path d="M{hx + 30} {hy + 62}v-30l28 -6v30" class="covernote"/>'
               f'<circle cx="{hx + 26}" cy="{hy + 62}" r="5" class="covernotef"/><circle cx="{hx + 54}" cy="{hy + 56}" r="5" class="covernotef"/>')
    out.append(mtext(hx + 108, hy + 22, "plyk", "PLAYLIST") + mtext(hx + 108, hy + 52, "plyh", MIX)
               + mtext(hx + 108, hy + 76, "plys", f"{count} songs"))
    by_ = hy + 112
    out.append(f'<circle class="plybtn" cx="{hx + 22}" cy="{by_ + 16}" r="19"/><path class="plytri" d="M{hx + 16} {by_ + 6}v20l16 -10z"/>')
    ly = by_ + 50
    vis = h - (ly - y) - 14
    rid = f"rows{tag}{int(x)}{int(y)}{int(w)}"
    rows_svg = []
    yy = ly
    for i, (title, artist, length) in enumerate(rows):
        hl = hilite and i in hilite
        anim = rise(new_t + 0.03 * hilite.index(i), dur, 6) if hl and new_t else ""
        rows_svg.append(f'<g class="plyrow{" hl" if hl else ""}">{anim}'
                        + (f'<rect class="plyhl" x="{x + 12}" y="{yy - 4}" width="{w - 24}" height="34" rx="5"/>' if hl else "")
                        + mtext(x + 22, yy + 17, "plyn", str(i + 1 if not hl else count - len(hilite) + hilite.index(i) + 1))
                        + mtext(x + 52, yy + 12, "plyt", title) + mtext(x + 52, yy + 27, "plya", artist)
                        + mtext(x + w - 22, yy + 17, "plyn", length, anchor="end") + "</g>")
        yy += 38
    scr = ""
    if scroll:
        span = 38 * (len(rows) - 3)
        t0, t1 = scroll
        scr = at("transform", [(0, "0 0"), (t0, "0 0"), ((t0 + t1) / 2, f"0 {-span}"), (t1, "0 0")], dur, ease=True,
                 tag="animateTransform", extra='type="translate"')
    out.append(f'<clipPath id="{rid}"><rect x="{x}" y="{ly - 6}" width="{w}" height="{vis}"/></clipPath>'
               f'<g clip-path="url(#{rid})"><g>{scr}{"".join(rows_svg)}</g></g>')
    return "".join(out), hx + 52, by_


def result_card(x: float, y: float, w: float, head: list[tuple[str, bool]], sub: str, misses: list[tuple[int, str, str]],
                t: float, dur: str, *, link: str) -> str:
    h = 82 + 22 * len(misses) + 44
    out = [f'<g class="rcard">{rise(t, dur, 12)}<rect class="rcbg" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>']
    hx = x + 16
    parts = "".join(f'<tspan{" class=" + chr(34) + "a" + chr(34) if s == link else ""}>{escape(_nb(s))}</tspan>' for s, _ in head)
    out.append(f'<text class="rchead" x="{hx}" y="{y + 28}" xml:space="preserve">{parts}</text>' + mtext(hx, y + 50, "rcsub", sub))
    yy = y + 76
    for pos, artist, title in misses:
        out.append(mtext(hx, yy, "rcmiss", f"{pos}.  {artist} – {title}"))
        yy += 22
    bx = x + w - 16
    btns = ["Close"] + (["Copy missing list"] if misses else [])
    for label in btns:
        bw = 16 + 7.6 * len(label)
        bx -= bw
        out.append(f'<rect class="rcbtn" x="{bx}" y="{yy}" width="{bw}" height="28" rx="14"/>'
                   + mtext(bx + bw / 2, yy + 18, "rcbtnt", label, anchor="middle"))
        bx -= 8
    out.append("</g>")
    return "".join(out)


def copy_scene(*, narrow: bool = False) -> str:
    t = COPY_T
    if narrow:
        w, h = 440, 1040
        x, y, pw, ph = 16, 16, 408, 470
        rx, ry, rw = 16, 510, 408
        lx, ly, lw = 36, 740, 368
    else:
        w, h = 1040, 560
        x, y, pw, ph = 24, 24, 560, 500
        rx, ry, rw = 604, 300, 412
        lx, ly, lw = 624, 30, 372
    pl_, bx, byy = player(x, y, pw, ph, MIX_ROWS, scroll=(P_READ, P_MATCH - 0.02), dur=t, count=MIX_TOTAL, tag="c")
    btn_w = 196
    states = [(0, "Copy to TIDAL", ""), (P_CLICK, "Reading songs…", "spin"), (P_READ + 0.06, "Reading 14/40…", "spin"),
              (P_READ + 0.13, "Reading 31/40…", "spin"), (P_READ + 0.2, "Reading 40/40…", "spin"),
              (P_MATCH, "Matching 12/40…", "spin"), (P_MATCH + 0.06, "Matching 29/40…", "spin"),
              (P_MATCH + 0.12, "Matching 40/40…", "spin"), (P_ADD, f"Adding {MIX_ADDED}/{MIX_ADDED}…", "spin"),
              (P_DONE, f"Copied {MIX_ADDED}/{MIX_TOTAL}", "done")]
    cp = pill(bx, byy, states, t, w=btn_w)
    cur = cursor([(0, x + pw - 60, y + ph - 40), (P_CLICK - 0.06, bx + 80, byy + 18), (P_CLICK + 0.06, bx + 80, byy + 18),
                  (P_CLICK + 0.14, bx + btn_w + 24, byy + 30)], t)
    rc = result_card(rx, ry, rw, [(f"{MIX_ADDED} of {MIX_TOTAL} songs copied to ", True), (MIX, True)],
                     f"2 not found on TIDAL · 41.8s", MIX_MISSES, P_DONE + 0.02, t, link=MIX)
    arrive = [(title, artist, P_ADD + 0.03 * i) for i, (title, artist, _) in enumerate(MIX_ROWS[:4])]
    pls = plist(lx, ly, lw, MIX, [], arrive, t, more=(f"+ {MIX_ADDED - 4} more, in the same order", P_ADD + 0.12), narrow=narrow)
    if narrow:
        rc = result_card(rx, ry, rw, [(f"{MIX_ADDED} of {MIX_TOTAL} songs copied to ", True), (MIX, True)],
                         "2 not found on TIDAL · 41.8s", MIX_MISSES, P_DONE + 0.02, t, link=MIX)
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + pl_ + cp + pls + rc
            + ripple(bx + 90, byy + 16, P_CLICK, t, cls="ripple red") + cur)
    return svg(w, h, "narrow" if narrow else "wide", "copyn" if narrow else "copyw",
               "Copy a Spotify playlist to TIDAL", COPY_DESC, body)


# --- Tutorial: sync it later ---------------------------------------------------------------------

SYNC_T = "8s"
Y_NEW, Y_CLICK, Y_DONE = 0.08, 0.3, 0.58
STEPS["sync"] = (8.0, [
    (0.0, "Open a Spotify playlist you copied before. The button now reads Sync to TIDAL."),
    (Y_NEW, "Songs added on Spotify since last time sit at the end of the list."),
    (Y_CLICK, "Click Sync to TIDAL. Only the new songs, and last time's misses, are searched."),
    (Y_DONE, "They're added to the end of the same TIDAL playlist. Nothing is ever removed."),
])
SYNC_DESC = (f"The same Spotify playlist, {MIX}, now has three new songs at the end, and its button reads Sync to TIDAL. "
             f"A click matches only those three, the button ends on Added 3 new, the card says Added 3 new songs to {MIX}, "
             f"{MIX_ADDED} already there, and the three songs appear at the end of the same TIDAL playlist.")


def sync_scene(*, narrow: bool = False) -> str:
    t = SYNC_T
    if narrow:
        w, h = 440, 1040
        x, y, pw, ph = 16, 16, 408, 470
        rx, ry, rw = 16, 510, 408
        lx, ly, lw = 36, 660, 368
    else:
        w, h = 1040, 560
        x, y, pw, ph = 24, 24, 560, 500
        rx, ry, rw = 604, 376, 412
        lx, ly, lw = 624, 36, 372
    total = MIX_TOTAL + len(MIX_NEW)
    rows = MIX_ROWS[-3:] + MIX_NEW
    pl_, bx, byy = player(x, y, pw, ph, rows, scroll=None, dur=t, count=total,
                          hilite=list(range(3, 3 + len(MIX_NEW))), new_t=Y_NEW, tag="s")
    states = [(0, "Sync to TIDAL", ""), (Y_CLICK, "Matching 3/3…", "spin"), (Y_CLICK + 0.12, "Adding 3/3…", "spin"),
              (Y_DONE, f"Added {len(MIX_NEW)} new", "done")]
    cp = pill(bx, byy, states, t, w=176)
    cur = cursor([(0, x + pw - 60, y + ph - 40), (Y_CLICK - 0.08, bx + 80, byy + 18), (Y_CLICK + 0.06, bx + 80, byy + 18),
                  (Y_CLICK + 0.14, bx + 200, byy + 30)], t)
    rc = result_card(rx, ry, rw, [(f"Added {len(MIX_NEW)} new songs to ", True), (MIX, True)],
                     f"{MIX_ADDED} already there · 3.2s", [], Y_DONE + 0.02, t, link=MIX)
    old = [(a, b) for a, b, _ in MIX_ROWS[-3:]]
    new = [(a, b, Y_DONE + 0.03 * i) for i, (a, b, _) in enumerate(MIX_NEW)]
    pls = plist(lx, ly, lw, MIX, [("…", f"{MIX_ADDED - 3} songs from the first copy")] + old, new, t, narrow=narrow)
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + pl_ + cp + pls + rc
            + ripple(bx + 90, byy + 16, Y_CLICK, t, cls="ripple red") + cur)
    return svg(w, h, "narrow" if narrow else "wide", "syncn" if narrow else "syncw",
               "Sync a copied playlist later", SYNC_DESC, body)


# --- Setup: build it and load it into Chrome -----------------------------------------------------

BUILD_T = "11s"
B_INSTALL, B_BUILD, B_DEV, B_LOAD, B_PICK, B_CARD = 0.04, 0.2, 0.4, 0.52, 0.62, 0.76
STEPS["build"] = (11.0, [
    (0.0, "Get the code, then run npm install."),
    (B_BUILD, "Run npm run build. It type-checks and writes the extension to dist/."),
    (B_DEV, "Open chrome://extensions and turn on Developer mode."),
    (B_LOAD, "Click Load unpacked…"),
    (B_PICK, "…and pick the dist/ folder."),
    (B_CARD, "Rawk On appears, switched on. Pin it from the puzzle-piece menu if you like."),
])
BUILD_DESC = ("A terminal runs git clone, npm install and npm run build, and dist/ appears. Then the Chrome extensions "
              "page: Developer mode switches on, Load unpacked opens a folder picker, dist is chosen, and a Rawk On card "
              f"appears, version {S.version()}, switched on.")


def build_scene(*, narrow: bool = False) -> str:
    t = BUILD_T
    if narrow:
        w, h = 440, 900
        tx, ty, tw, th = 16, 16, 408, 250
        ex, ey, ew, eh = 16, 300, 408, 580
    else:
        w, h = 1040, 500
        tx, ty, tw, th = 24, 24, 420, 300
        ex, ey, ew, eh = 476, 24, 540, 452
    lines = [
        (0.0, "$ git clone https://github.com/ry-ops/rawk-on", "cmd"),
        (0.02, "$ cd rawk-on", "cmd"),
        (B_INSTALL, "$ npm install", "cmd"),
        (B_INSTALL + 0.08, "added packages", "out"),
        (B_BUILD, "$ npm run build", "cmd"),
        (B_BUILD + 0.1, "✓ type-checked, built dist/", "ok"),
    ]
    if narrow:
        lines[0] = (0.0, "$ git clone …/ry-ops/rawk-on", "cmd")
    term = [f'<g class="term"><rect class="termbg" x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="12"/>'
            f'<circle class="termdot" cx="{tx + 16}" cy="{ty + 16}" r="4"/><circle class="termdot" cx="{tx + 29}" cy="{ty + 16}" r="4"/>'
            f'<circle class="termdot" cx="{tx + 42}" cy="{ty + 16}" r="4"/>']
    yy = ty + 52
    for tt, s, cls in lines:
        term.append(f'<text class="tm {cls}" x="{tx + 18}" y="{yy}">{show(tt, t) if tt else ""}{escape(s)}</text>')
        yy += 28
    term.append(f'<g>{show(B_BUILD + 0.12, t)}<path class="folder" d="M{tx + 18} {yy + 4}h16l4 5h22v26h-42z"/>'
                + mtext(tx + 72, yy + 26, "tm ok", "dist/") + "</g></g>")
    # the extensions page
    pg = [browser(ex, ey, ew, eh, "chrome://extensions"),
          mtext(ex + 20, ey + 70, "pghead", "Extensions"),
          mtext(ex + ew - 86, ey + 70, "pgsmall", "Developer mode", anchor="end")]
    sx, sy = ex + ew - 70, ey + 56
    pg.append(f'<rect class="sw off" x="{sx}" y="{sy}" width="44" height="22" rx="11"/>'
              f'<rect class="sw on" x="{sx}" y="{sy}" width="44" height="22" rx="11">{show(B_DEV, t)}</rect>'
              f'<circle class="swk" cx="{sx + 33}" cy="{sy + 11}" r="8">{at("cx", [(0, str(sx + 11)), (B_DEV, str(sx + 11)), (B_DEV + 0.02, str(sx + 33))], t)}</circle>')
    bar_y = ey + 92
    btns = ["Load unpacked", "Pack extension", "Update"]
    bxx = ex + 20
    tb = [f'<g>{show(B_DEV + 0.02, t)}']
    for i, b in enumerate(btns):
        bw = 22 + 7.8 * len(b)
        tb.append(f'<rect class="xbtn{" hot" if i == 0 else ""}" x="{bxx}" y="{bar_y}" width="{bw}" height="30" rx="6"/>'
                  + mtext(bxx + bw / 2, bar_y + 20, "xbtnt", b, anchor="middle"))
        if i == 0:
            load_x = bxx + bw / 2
        bxx += bw + 10
        if narrow and i == 1:
            break
    tb.append("</g>")
    pg += tb
    # the folder picker
    dx, dy, dw = ex + 40, ey + 140, ew - 80
    picker = (f'<g class="picker" opacity="0">{blink(B_LOAD + 0.02, B_CARD - 0.02, t)}'
              f'<rect class="dlg" x="{dx}" y="{dy}" width="{dw}" height="200" rx="10"/>'
              + mtext(dx + 16, dy + 28, "dlgt", "Select the extension directory"))
    for i, f in enumerate(["dist", "docs", "node_modules", "public", "src"]):
        fy = dy + 46 + 26 * i
        hl = f == "dist"
        picker += (f'<rect class="dlgrow" x="{dx + 12}" y="{fy}" width="{dw - 24}" height="24" rx="4" opacity="0">'
                   f'{show(B_PICK, t, fade=0.004) if hl else ""}</rect>' if hl else "")
        picker += (f'<path class="folder sm" d="M{dx + 22} {fy + 6}h8l2 3h10v11h-20z"/>'
                   + mtext(dx + 52, fy + 17, "dlgf", f))
    sel_x = dx + dw - 86
    picker += (f'<rect class="xbtn hot" x="{sel_x}" y="{dy + 166}" width="72" height="26" rx="6"/>'
               + mtext(sel_x + 36, dy + 184, "xbtnt", "Select", anchor="middle") + "</g>")
    # the extension's card
    kx, ky, kw = ex + 20, ey + 144, ew - 40
    kcard = (f'<g>{rise(B_CARD, t, 10)}<rect class="xcard" x="{kx}" y="{ky}" width="{kw}" height="150" rx="10"/>'
             f'<rect x="{kx + 16}" y="{ky + 16}" width="44" height="44" rx="10" fill="{PILL}"/>{horns(kx + 20, ky + 20, 36)}'
             + mtext(kx + 74, ky + 34, "xname", "Rawk On") + mtext(kx + 160, ky + 34, "xver", S.version())
             + mtext(kx + 74, ky + 56, "xdesc", "Add songs from The Current’s streams to a daily")
             + mtext(kx + 74, ky + 74, "xdesc", "TIDAL or Spotify playlist, and copy Spotify…")
             + mtext(kx + 16, ky + 106, "xid", f"ID: {S.extension_id()}")
             + f'<rect class="sw on" x="{kx + kw - 60}" y="{ky + 116}" width="44" height="22" rx="11"/>'
               f'<circle class="swk" cx="{kx + kw - 27}" cy="{ky + 127}" r="8"/></g>')
    cur = cursor([(0, ex + ew - 40, ey + eh - 30), (B_DEV - 0.06, sx + 22, sy + 12), (B_LOAD - 0.04, load_x, bar_y + 16),
                  (B_PICK - 0.04, dx + 60, dy + 58), (B_PICK + 0.04, sel_x + 36, dy + 180), (1, sel_x + 30, dy + 230)], t)
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + "".join(term) + "".join(pg) + picker + kcard
            + ripple(sx + 22, sy + 11, B_DEV, t, cls="ripple red") + ripple(load_x, bar_y + 15, B_LOAD, t, cls="ripple red")
            + ripple(dx + 60, dy + 58, B_PICK, t, cls="ripple red") + ripple(sel_x + 36, dy + 180, B_PICK + 0.06, t, cls="ripple red")
            + cur)
    return svg(w, h, "narrow" if narrow else "wide", "buildn" if narrow else "buildw",
               "Build Rawk On and load it into Chrome", BUILD_DESC, body)


# --- Setup: connect your music service -----------------------------------------------------------

CONN_T = "14s"
K_TAB, K_COPY, K_PASTE, K_SAVE1, K_ID, K_SAVE2, K_LOGIN, K_OK = 0.04, 0.14, 0.26, 0.34, 0.46, 0.58, 0.7, 0.8
REDIRECT = f"https://{S.extension_id()}.chromiumapp.org/"
CLIENT_ID = "a1B2c3D4e5F6g7H8"   # made up
STEPS["connect"] = (14.0, [
    (0.0, "Click the Rawk On icon, then Settings & login."),
    (K_TAB, "Choose TIDAL or Spotify with the tab at the top."),
    (K_COPY, "Copy the Redirect URI that Settings shows."),
    (K_PASTE, "In your developer app, add that exact URI to its Redirect URIs, and Save there."),
    (K_ID, "Copy the app's Client ID…"),
    (K_SAVE2, "…paste it into Settings and click Save client ID."),
    (K_LOGIN, "Click Log in and approve the consent screen."),
    (K_OK, "The dot turns green: Connected. That's the one-time setup done."),
])
CONN_DESC = ("The Rawk On Settings page beside a developer dashboard. TIDAL is chosen; the Redirect URI is copied from "
             "Settings and pasted into the app's Redirect URIs, then saved; the app's Client ID is copied back into "
             "Settings and saved (Saved ✓); Log in to TIDAL is clicked and the status dot turns green: Connected to TIDAL.")


def connect_scene(*, narrow: bool = False) -> str:
    t = CONN_T
    if narrow:
        w, h = 440, 1060
        sx, sy, sw = 16, 16, 408
        dx, dy, dw = 16, 640, 408
    else:
        w, h = 1040, 600
        sx, sy, sw = 24, 24, 520
        dx, dy, dw = 580, 120, 436
    uri = REDIRECT if not narrow else REDIRECT[:30] + "…"
    opt = f"chrome-extension://{S.extension_id()[:6]}…/src/options/index.html" if not narrow else "chrome-extension://…/options"
    S_ = [browser(sx, sy, sw, 552 if not narrow else 590, opt),
          f'<rect x="{sx + 20}" y="{sy + 50}" width="30" height="30" rx="7" fill="{PILL}"/>{horns(sx + 23, sy + 53, 24)}',
          mtext(sx + 60, sy + 72, "sethead", "Rawk On")]
    y0 = sy + 106
    S_.append(mtext(sx + 20, y0, "sech", S.UI["opt_1"][1]))
    S_.append(f'<rect class="tab on" x="{sx + 20}" y="{y0 + 10}" width="90" height="30" rx="7"/>'
              f'<rect class="tab" x="{sx + 116}" y="{y0 + 10}" width="90" height="30" rx="7"/>'
              f'<rect class="tab sel" x="{sx + 20}" y="{y0 + 10}" width="90" height="30" rx="7">{show(K_TAB, t)}</rect>'
              + mtext(sx + 65, y0 + 30, "tabt", "TIDAL", hide(K_TAB, t), anchor="middle")
              + f'<text class="tabt sel" x="{sx + 65}" y="{y0 + 30}" text-anchor="middle">{show(K_TAB, t)}TIDAL</text>'
              + mtext(sx + 161, y0 + 30, "tabt", "Spotify", anchor="middle"))
    y1 = y0 + 76
    S_.append(mtext(sx + 20, y1, "sech", S.UI["opt_2"][1]) + mtext(sx + 20, y1 + 22, "setlbl", "Client ID"))
    S_.append(f'<rect class="field" x="{sx + 20}" y="{y1 + 30}" width="{sw - 40}" height="30" rx="6"/>'
              + mtext(sx + 30, y1 + 50, "fieldph", "your app client ID", hide(K_SAVE2 - 0.02, t))
              + f'<text class="fieldt" x="{sx + 30}" y="{y1 + 50}" opacity="1">{show(K_SAVE2 - 0.02, t)}{CLIENT_ID}</text>')
    S_.append(f'<rect class="sbtn" x="{sx + 20}" y="{y1 + 70}" width="118" height="28" rx="6"/>'
              + mtext(sx + 79, y1 + 89, "sbtnt", "Save client ID", anchor="middle")
              + mtext(sx + 150, y1 + 89, "okmsg", "Saved ✓", blink(K_SAVE2 + 0.02, K_SAVE2 + 0.12, t)).replace('class="okmsg"', 'class="okmsg" opacity="0"'))
    y2 = y1 + 132
    S_.append(mtext(sx + 20, y2, "sech", "3 · Register this redirect URI" + ("" if narrow else " (required)")))
    S_.append(f'<rect class="codebox" x="{sx + 20}" y="{y2 + 12}" width="{sw - 40}" height="34" rx="6"/>'
              + mtext(sx + 30, y2 + 34, "codet", uri))
    cbx = sx + sw - 84
    S_.append(f'<rect class="sbtn" x="{cbx}" y="{y2 + 17}" width="56" height="24" rx="6"/>'
              + mtext(cbx + 28, y2 + 33, "sbtnt", "Copy", hide(K_COPY, t, fade=0.004), anchor="middle")
              + f'<text class="sbtnt" x="{cbx + 28}" y="{y2 + 33}" text-anchor="middle" opacity="0">{blink(K_COPY, K_COPY + 0.1, t)}Copied ✓</text>'
              + f'<text class="sbtnt" x="{cbx + 28}" y="{y2 + 33}" text-anchor="middle" opacity="1">{show(K_COPY + 0.1, t, fade=0.004)}Copy</text>')
    y3 = y2 + 80
    S_.append(mtext(sx + 20, y3, "sech", S.UI["opt_4"][1]))
    S_.append(f'<circle class="dot off" cx="{sx + 28}" cy="{y3 + 22}" r="6"/>'
              f'<circle class="dot on" cx="{sx + 28}" cy="{y3 + 22}" r="6">{show(K_OK, t)}</circle>'
              + mtext(sx + 42, y3 + 27, "setlbl", "Not connected to TIDAL", hide(K_OK, t))
              + f'<text class="setlbl ok" x="{sx + 42}" y="{y3 + 27}">{show(K_OK, t)}Connected to TIDAL</text>')
    lbx = sx + 20
    S_.append(f'<rect class="sbtn pri" x="{lbx}" y="{y3 + 40}" width="130" height="30" rx="6"/>'
              + mtext(lbx + 65, y3 + 60, "sbtnt pri", "Log in to TIDAL", anchor="middle"))
    # the developer dashboard
    D = [browser(dx, dy, dw, 360, "developer.tidal.com/dashboard"),
         mtext(dx + 20, dy + 66, "pghead", "Rawk On"), mtext(dx + 20, dy + 86, "pgsmall", "your app")]
    D.append(mtext(dx + 20, dy + 124, "setlbl", "Client ID"))
    D.append(f'<rect class="codebox" x="{dx + 20}" y="{dy + 132}" width="{dw - 40}" height="32" rx="6"/>'
             + mtext(dx + 30, dy + 153, "codet", CLIENT_ID))
    ccx = dx + dw - 84
    D.append(f'<rect class="sbtn" x="{ccx}" y="{dy + 136}" width="56" height="24" rx="6"/>'
             + mtext(ccx + 28, dy + 152, "sbtnt", "Copy", anchor="middle"))
    D.append(mtext(dx + 20, dy + 196, "setlbl", "Redirect URIs"))
    D.append(f'<rect class="field" x="{dx + 20}" y="{dy + 204}" width="{dw - 40}" height="32" rx="6"/>'
             + f'<text class="fieldt" x="{dx + 30}" y="{dy + 225}">{show(K_PASTE, t)}{escape(uri)}</text>')
    D.append(f'<rect class="sbtn" x="{dx + 20}" y="{dy + 250}" width="64" height="28" rx="6"/>'
             + mtext(dx + 52, dy + 269, "sbtnt", "Save", anchor="middle")
             + f'<text class="okmsg" x="{dx + 96}" y="{dy + 269}" opacity="0">{blink(K_SAVE1, K_SAVE1 + 0.1, t)}Saved</text>')
    D.append(f'<g opacity="0">{blink(K_LOGIN + 0.02, K_OK - 0.01, t)}<rect class="dlg" x="{dx + 60}" y="{dy + 120}" width="{dw - 120}" height="120" rx="10"/>'
             + mtext(dx + dw / 2, dy + 160, "dlgt", "Rawk On wants to", anchor="middle")
             + mtext(dx + dw / 2, dy + 182, "pgsmall", "read and edit your playlists", anchor="middle")
             + f'<rect class="xbtn hot" x="{dx + dw / 2 - 40}" y="{dy + 198}" width="80" height="28" rx="6"/>'
             + mtext(dx + dw / 2, dy + 217, "xbtnt", "Allow", anchor="middle") + "</g>")
    D.append(mtext(dx + dw / 2, dy + 392, "cap", "Spotify also needs your account under User Management", anchor="middle")
             if not narrow else "")
    # the two copies travel between the windows
    if narrow:
        a = f"M{cbx + 58} {y2 + 29} C 436 {y2 + 29} 436 {dy + 220} {dx + dw - 12} {dy + 220}"
        b = f"M{dx + dw - 12} {dy + 148} C 432 {dy + 148} 432 {y1 + 45} {sx + sw - 12} {y1 + 45}"
    else:
        a = f"M{cbx + 60} {y2 + 29} C {sx + sw + 40} {y2 + 29} {dx - 30} {dy + 220} {dx + 16} {dy + 220}"
        b = f"M{dx + 16} {dy + 148} C {dx - 40} {dy + 148} {sx + sw + 30} {y1 + 45} {sx + sw - 16} {y1 + 45}"
    flows = (f'<path class="flow" d="{a}" pathLength="1000" stroke-dasharray="1000" marker-end="url(#arrow)">{draw(K_COPY, K_PASTE, t)}</path>'
             + pulse(a, K_COPY, K_PASTE, t, r=6)
             + f'<path class="flow" d="{b}" pathLength="1000" stroke-dasharray="1000" marker-end="url(#arrow)">{draw(K_ID, K_SAVE2 - 0.02, t)}</path>'
             + pulse(b, K_ID, K_SAVE2 - 0.02, t, r=6))
    cur = cursor([(0, sx + 200, sy + 300), (K_TAB - 0.03, sx + 65, y0 + 26), (K_COPY - 0.04, cbx + 28, y2 + 30),
                  (K_SAVE1 - 0.04, dx + 52, dy + 264), (K_ID - 0.04, ccx + 28, dy + 148), (K_SAVE2 - 0.01, sx + 79, y1 + 84),
                  (K_LOGIN - 0.03, lbx + 65, y3 + 56), (K_LOGIN + 0.04, dx + dw / 2, dy + 212), (1, dx + dw / 2, dy + 212)], t)
    body = (f'<rect class="bg" width="{w}" height="{h}"/>' + "".join(S_) + "".join(D) + flows
            + ripple(sx + 65, y0 + 26, K_TAB, t, cls="ripple red") + ripple(cbx + 28, y2 + 29, K_COPY, t, cls="ripple red")
            + ripple(dx + 52, dy + 264, K_SAVE1, t, cls="ripple red") + ripple(ccx + 28, dy + 148, K_ID, t, cls="ripple red")
            + ripple(sx + 79, y1 + 84, K_SAVE2, t, cls="ripple red") + ripple(lbx + 65, y3 + 55, K_LOGIN, t, cls="ripple red")
            + ripple(dx + dw / 2, dy + 212, K_LOGIN + 0.06, t, cls="ripple red")
            + cur)
    return svg(w, h, "narrow" if narrow else "wide", "connn" if narrow else "connw",
               "Connect your music service, once", CONN_DESC, body)


# --- Stations: one dial, its own playlist each ---------------------------------------------------

DIAL_T = "9s"


def stations_scene(*, narrow: bool = False) -> str:
    t = DIAL_T
    st = S.streams()
    n = len(st)
    if narrow:
        w, h = 440, 330
        x0, x1, dy = 40, 400, 150
    else:
        w, h = 1040, 300
        x0, x1, dy = 60, 980, 140
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    out = [f'<rect class="bg" width="{w}" height="{h}"/>',
           f'<rect class="dialbox" x="{x0 - 30}" y="{dy - 60}" width="{x1 - x0 + 60}" height="110" rx="16"/>',
           f'<path class="dialline" d="M{x0} {dy}H{x1}"/>']
    for i, x in enumerate(xs):
        out.append(f'<path class="dialtick" d="M{x:g} {dy - 14}V{dy + 14}"/>')
        if not narrow:
            out.append(mtext(x, dy + 34, "dialn", str(i + 1), anchor="middle"))
    # the needle visits each station, ends on the first
    seg = 0.8 / n
    order = list(range(1, n)) + [0]
    frames = [(0, xs[0] - xs[0], 0)]
    for k, i in enumerate(order):
        tt = 0.06 + seg * (k + 1)
        frames.append((tt - seg * 0.45, xs[i] - xs[0], 0))
        frames.append((tt, xs[i] - xs[0], 0))
    out.append(f'<g transform="translate({xs[0]:g} 0)"><g>{move(frames, t)}'
               f'<path class="needle" d="M0 {dy - 40}V{dy + 26}"/><circle class="needlek" cx="0" cy="{dy - 44}" r="6"/></g></g>')
    ny = dy - 82
    for k, i in enumerate(order):
        slug, label = st[i]
        tt = 0.06 + seg * (k + 1)
        last = k == len(order) - 1
        anim = show(tt, t) if last else blink(tt, tt + seg * 0.55, t)
        op = "" if last else ' opacity="0"'
        out.append(f'<g{op}>{anim}' + mtext(w / 2, ny, "dialnow", label, anchor="middle")
                   + mtext(w / 2, dy + 80, "dialpl", S.daily_name(label, DATE), anchor="middle") + "</g>")
    out.append(mtext(w / 2, h - 14, "cap", f"{n} stations, each with its own daily playlist", anchor="middle"))
    desc = ("A tuner dial with " + str(n) + " stations: " + ", ".join(l for _, l in st)
            + f". The needle visits each in turn; each has its own daily playlist, like {S.daily_name(st[1][1], DATE)}.")
    return svg(w, h, "narrow" if narrow else "wide", "dialn" if narrow else "dialw",
               "Every stream in The Current's family", desc, "".join(out))


# --- How it's built ------------------------------------------------------------------------------

ARCH_T = "8s"


def _box(x: float, y: float, w: float, h: float, title: str, lines: list[str], t_on: float, dur: str) -> str:
    out = [f'<g class="node"><rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12"/>'
           f'<rect class="lit" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12" opacity="0">{blink(t_on, t_on + 0.12, dur)}</rect>',
           mtext(x + 16, y + 26, "boxtitle", title)]
    for i, ln in enumerate(lines):
        out.append(mtext(x + 16, y + 48 + 18 * i, "boxline", ln))
    out.append("</g>")
    return "".join(out)


def arch_scene(*, narrow: bool = False) -> str:
    t = ARCH_T
    if narrow:
        w, h = 440, 780
        B = {"page": (16, 20, 200, 110), "spot": (224, 20, 200, 110), "sw": (60, 220, 320, 110),
             "match": (16, 420, 200, 110), "store": (224, 420, 200, 110), "tidal": (16, 640, 200, 110),
             "spotify": (224, 640, 200, 110)}
    else:
        w, h = 1040, 470
        B = {"page": (20, 40, 230, 120), "spot": (20, 300, 230, 120), "sw": (360, 170, 280, 120),
             "match": (360, 340, 280, 100), "store": (360, 20, 280, 100), "tidal": (760, 60, 260, 120),
             "spotify": (760, 280, 260, 120)}
    lines = {
        "page": ("Content script", ["thecurrent.org pages", "the Add pills"]),
        "spot": ("Content script", ["open.spotify.com", "Copy / Sync to TIDAL"]),
        "sw": ("Service worker", ["routes to the active", "MusicProvider"]),
        "match": ("shared/match.ts", ["title + artist + album", "+ length"]),
        "store": ("chrome.storage.local", ["tokens, playlist cache,", "copy links"]),
        "tidal": ("TIDAL provider", ["JSON:API, PKCE login", "search, playlists"]),
        "spotify": ("Spotify provider", ["REST, PKCE login", "search, playlists"]),
    }
    on = {"page": 0.05, "sw": 0.2, "match": 0.32, "store": 0.44, "tidal": 0.56, "spot": 0.7, "spotify": 0.6}

    def c(k: str, side: str) -> tuple[float, float]:
        x, y, bw, bh = B[k]
        return {"r": (x + bw, y + bh / 2), "l": (x, y + bh / 2), "t": (x + bw / 2, y), "b": (x + bw / 2, y + bh)}[side]

    def link(a: tuple[float, float], b: tuple[float, float]) -> str:
        (ax, ay), (bx, by) = a, b
        if narrow:
            return f"M{ax:g} {ay:g} C {ax:g} {(ay + by) / 2:g} {bx:g} {(ay + by) / 2:g} {bx:g} {by:g}"
        return f"M{ax:g} {ay:g} C {(ax + bx) / 2:g} {ay:g} {(ax + bx) / 2:g} {by:g} {bx:g} {by:g}"

    if narrow:
        paths = [("page", link(c("page", "b"), c("sw", "t")), 0.08, 0.2), ("match", link(c("sw", "b"), c("match", "t")), 0.22, 0.32),
                 ("store", link(c("sw", "b"), c("store", "t")), 0.34, 0.44), ("tidal", link(c("match", "b"), c("tidal", "t")), 0.46, 0.56),
                 ("spot", link(c("spot", "b"), c("sw", "t")), 0.62, 0.72), ("spotify", link(c("store", "b"), c("spotify", "t")), 0.5, 0.6)]
    else:
        paths = [("page", link(c("page", "r"), c("sw", "l")), 0.08, 0.2), ("match", link(c("sw", "b"), c("match", "t")), 0.22, 0.32),
                 ("store", link(c("sw", "t"), c("store", "b")), 0.34, 0.44), ("tidal", link(c("sw", "r"), c("tidal", "l")), 0.46, 0.56),
                 ("spot", link(c("spot", "r"), c("sw", "l")), 0.62, 0.72), ("spotify", link(c("sw", "r"), c("spotify", "l")), 0.5, 0.6)]
    out = [f'<rect class="bg" width="{w}" height="{h}"/>']
    for _, d, t0, t1 in paths:
        out.append(f'<path class="wire" d="{d}"/>' + pulse(d, t0, t1, t, r=5))
    for k, (x, y, bw, bh) in B.items():
        title, ls = lines[k]
        out.append(_box(x, y, bw, bh, title, ls, on[k], t))
    desc = ("A content script on thecurrent.org and another on open.spotify.com both message the MV3 service worker, which "
            "routes to the active provider, TIDAL or Spotify, each with its own PKCE login, search and playlist writes. "
            "shared/match.ts scores the candidates; chrome.storage.local keeps tokens, the playlist cache and copy links.")
    return svg(w, h, "narrow" if narrow else "wide", "archn" if narrow else "archw", "How Rawk On is built", desc, "".join(out))


# --- Roadmap: one road, four browsers ------------------------------------------------------------

ROAD_T = "6s"


def road_scene(*, narrow: bool = False) -> str:
    t = ROAD_T
    rows = S.roadmap()
    names = [re.sub(r"\*", "", r[0]) for r in rows]
    order = ["Chrome", "Microsoft Edge", "Firefox", "Safari"]
    S.need(sorted(order) == sorted(names), "the browsers in ROADMAP.md")
    status = {re.sub(r"\*", "", r[0]): re.sub(r"\*", "", r[1]).split(".")[0] for r in rows}
    if narrow:
        w, h = 440, 520
        pts = [(80, 60 + 120 * i) for i in range(4)]
        d = "M80 30 V 470"
    else:
        w, h = 1040, 260
        pts = [(110 + 270 * i, 120) for i in range(4)]
        d = "M40 120 H 1000"
    out = [f'<rect class="bg" width="{w}" height="{h}"/>', f'<path class="roadfar" d="{d}"/>',
           f'<path class="road" d="{d}" pathLength="1000" stroke-dasharray="1000">{draw(0.02, 0.2, t)}</path>']
    for i, (name, (x, y)) in enumerate(zip(order, pts)):
        done = i == 0
        tt = 0.2 + 0.16 * i
        out.append(f'<circle class="mile{" done" if done else ""}" cx="{x}" cy="{y}" r="{12 if done else 9}">{show(tt, t)}</circle>')
        if narrow:
            out.append(f'<g>{rise(tt, t, 6)}' + mtext(x + 30, y - 2, "milet", name) + mtext(x + 30, y + 20, "miles", status[name]) + "</g>")
        else:
            out.append(f'<g>{rise(tt, t, 6)}' + mtext(x, y - 30, "milet", name, anchor="middle")
                       + mtext(x, y + 40, "miles", status[name], anchor="middle") + "</g>")
    desc = "A road with four stops: " + "; ".join(f"{n}: {status[n]}" for n in order) + "."
    return svg(w, h, "narrow" if narrow else "wide", "roadn" if narrow else "roadw", "Rawk On's road to more browsers", desc, "".join(out))


# --- Cards and icons ------------------------------------------------------------------------------

ICONS = {
    "one": '<rect x="6" y="10" width="32" height="24" rx="4"/><path d="M12 18h14M12 25h9" class="a"/><circle cx="33" cy="15" r="3" class="a"/>',
    "hour": '<circle cx="22" cy="22" r="15"/><path d="M22 13v9l6 4" class="a"/>',
    "match": '<path d="M8 30l9-9 6 6 13-14"/><circle cx="36" cy="13" r="3" class="a"/><path d="M8 37h28" class="a"/>',
    "switch": '<path d="M8 15h24l-6-6M36 29H12l6 6"/><circle cx="8" cy="15" r="2" class="a"/><circle cx="36" cy="29" r="2" class="a"/>',
    "copy": '<rect x="6" y="6" width="22" height="26" rx="3"/><rect x="16" y="13" width="22" height="26" rx="3" class="a"/>',
    "sync": '<path d="M34 16a12 12 0 0 0-22-3M10 28a12 12 0 0 0 22 3"/><path d="M12 6v7h7M32 38v-7h-7" class="a"/>',
    "retry": '<path d="M8 34h28M12 34V22M20 34V14M28 34V24M36 34V10" /><path d="M8 8l6 6" class="a"/>',
}


def icon(name: str) -> str:
    return f'<svg class="ico" viewBox="0 0 44 44" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


def logo() -> str:
    """Rawk On's mark for the header: the extension's own horns, in the page's ink (a CSS mask)."""
    return '<span class="logo" aria-hidden="true"></span>'


# --- Social card (rsvg has no CSS variables, so it carries its own paint) --------------------------

LIGHT = {"--bg": "#f2f0e9", "--ink": "#161514", "--stone": "#5f5d57", "--rule": "#d8d4c9"}


def social_card(stats: list[tuple[str, str]]) -> str:
    L = LIGHT
    cells = []
    for i, (n, label) in enumerate(stats):
        x = 70 + i * 160
        cells.append(
            f'<text x="{x}" y="540" font-family="Schibsted Grotesk" font-weight="700" font-size="42" fill="{L["--ink"]}">{escape(n)}</text>'
            f'<text x="{x}" y="568" font-family="JetBrains Mono" font-size="14" fill="{L["--stone"]}">{escape(label)}</text>')
    t = "0s"
    pl = pill(856, 150, [(0, "Added ✓", "done")], t, w=180, h=46)
    pl = re.sub(r'<animate[^>]*/>', "", pl)
    rows = [("Never Be Like You", "Flume"), ("Dry Spell", "Kacey Musgraves"), ("Palm Readers", "Palmyra"), (SONG[0], SONG[1])]
    ls = []
    for i, (a, b) in enumerate(rows):
        y = 268 + 52 * i
        hl = i == 3
        ls.append(f'<rect x="860" y="{y}" width="34" height="34" rx="4" fill="{DONE if hl else "#cfc9bd"}"/>'
                  f'<text x="906" y="{y + 15}" font-family="Schibsted Grotesk" font-weight="650" font-size="17" fill="{L["--ink"]}">{escape(a)}</text>'
                  f'<text x="906" y="{y + 33}" font-family="Schibsted Grotesk" font-size="14" fill="{L["--stone"]}">{escape(b)}</text>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="630" viewBox="0 0 1200 630">'
        f"<defs>{DEFS_INNER}</defs>"
        f'<style>.pilltxt{{font:600 22px "Schibsted Grotesk";fill:#fff}}</style>'
        f'<rect width="1200" height="630" fill="{L["--bg"]}"/>'
        f'<rect x="820" width="380" height="630" fill="#e9e4d8"/>'
        f'<path d="M820 0V630" stroke="{L["--rule"]}"/>'
        f'<g transform="translate(70 62)" fill="{L["--ink"]}"><svg width="33" height="37" viewBox="{RYOPS_BOX}"><path d="{RYOPS_PATH}"/></svg></g>'
        f'<text x="116" y="91" font-family="Schibsted Grotesk" font-weight="650" font-size="26" fill="{L["--ink"]}">ry-ops.dev</text>'
        f'<text x="70" y="214" font-family="Schibsted Grotesk" font-weight="700" font-size="108" letter-spacing="-4" fill="{L["--ink"]}">Rawk On</text>'
        f'<text x="70" y="272" font-family="Source Serif 4" font-size="32" fill="{L["--ink"]}">Hear it on the radio. Keep it</text>'
        f'<text x="70" y="314" font-family="Source Serif 4" font-size="32" fill="{L["--ink"]}">in your playlist, in one click.</text>'
        f'<text x="70" y="362" font-family="Source Serif 4" font-size="21" fill="{L["--stone"]}">The Current → TIDAL or Spotify · Spotify playlists → TIDAL</text>'
        f'<path d="M70 474H770" stroke="{L["--rule"]}"/>'
        f'<text x="860" y="244" font-family="JetBrains Mono" font-size="14" fill="{L["--stone"]}">{escape(S.daily_name(STATION, DATE))}</text>'
        + "".join(cells) + pl + "".join(ls)
        + f'<text x="1160" y="610" text-anchor="end" font-family="JetBrains Mono" font-size="14" fill="{L["--stone"]}">ry-ops.github.io/rawk-on</text>'
        + "</svg>"
    )
