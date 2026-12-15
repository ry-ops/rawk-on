"""Build Rawk On's GitHub Pages site: python3 site/build.py [OUTDIR] (default: _site).

Standard library only, so the Pages workflow needs nothing but Python. It writes the landing page,
index.html, and the privacy page, privacy/index.html. Their facts come from the repository through
site/source.py: the README's sections, docs/setup-tidal.md and docs/setup-spotify.md (the one-time
setup and its troubleshooting), ROADMAP.md (the browsers), and the code itself (the version, the
permissions and hosts in manifest.config.ts, the stations in src/shared/streams.ts, the playlist
names, the storage keys, the scoring weights in src/shared/match.ts, and every label the pictures
draw). The pictures (site/art.py) are animated tutorials; each carries its steps, and site.js lets
you step through them. The matcher (site/demo.js) runs the scoring from match.ts in your browser,
with weights this script copies out of match.ts.

ry-ops copy is first person singular. The README says "you" and, in Support, "I"; the FAQ quotes it
and the setup guides word for word, and site/test_site.py checks every answer is in the repo.

python3 site/build.py --og redraws site/og.png from site/art.py (rsvg-convert, or librsvg through
ctypes) and stamps site/og.json; site/test_site.py fails when the stamp is stale. site/PLAYBOOK.md
is the benchmark every ry-ops project site matches.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import source as S  # noqa: E402

NAME = "Rawk On"
SLUG = "ry-ops/rawk-on"
SITE = "https://ry-ops.github.io/rawk-on/"
PRIVACY = SITE + "privacy/"
REPO = "https://github.com/ry-ops/rawk-on"
BLOB = REPO + "/blob/main/"
STORE = S.store_url()      # the listing link, read from the README
STORE_V = S.store_version()  # the version the store has now; change it in the README
STORE_BEHIND = STORE_V != S.version()
TREE = REPO + "/tree/main/"
BRAND = "ry-ops"
BRAND_URL = "https://ry-ops.dev"
TITLE = "Rawk On: add songs from The Current to your TIDAL or Spotify playlist in one click"
DESC = ("A Chrome extension: hear a song on The Current, click Add, and it's in today's TIDAL or Spotify playlist. "
        "It copies Spotify playlists to TIDAL too.")
STAR = art.STAR
LEDE = ("Hear a song you love on The Current, click Add, and it's in today's TIDAL or Spotify playlist. "
        "It also copies a Spotify playlist to TIDAL and keeps the copy up to date.")

# Each README section maps to the question it answers and its anchor on the page. A README section
# that isn't listed here fails the build, so a new section can't silently go missing.
QUESTIONS = {
    "What it does": ("what", "What is Rawk On?"),
    "Use it": ("add", "How do I add a song from The Current?"),
    "How it's built": ("built", "How is Rawk On built?"),
    "Prerequisites": ("needs", "What do I need before I start?"),
    "Build & load": ("install", "How do I install Rawk On?"),
    "Connect your music service (one-time)": ("connect", "How do I connect TIDAL or Spotify?"),
    "Debugging": ("debug", "What if something doesn't work?"),
    "Chrome Web Store": ("store", "Is Rawk On in the Chrome Web Store?"),
    "Roadmap": ("browsers", "Which browsers does Rawk On run in?"),
    "Support": ("support", "How can I support Rawk On?"),
    "Credits": ("credits", "Who made the horns?"),
    "Changelog": ("changes", "What's new in Rawk On?"),
}

# Anchors for bands that aren't README sections.
EXTRA = {
    "hour": "How do I add a whole hour at once?",
    "copy": "How do I copy a Spotify playlist to TIDAL?",
    "sync": "How do I keep a copied playlist up to date?",
    "match": "How does Rawk On pick the right song?",
    "stations": "Which stations does it work with?",
    "privacy": "What does Rawk On do with my data?",
    "faq": "Rawk On FAQ",
}

# FAQ answers are passages from the README and the setup guides, word for word (site/test_site.py
# checks each). The README speaks to "you", which reads fine on a first-person page.
FAQ = [
    ("Do I need a paid TIDAL or Spotify account?",
     "A **paid subscription** for whichever service you use"),
    ("Why does Spotify say 403 Forbidden when I add a song?",
     "a new app starts in development mode, which surfaces as a confusing `403` on playlist writes (reads still work). "
     "The app owner needs Premium, **and** your listening account must be allowlisted under **User Management**."),
    ("Which account should I log in with?",
     "Log in with your **listening** account — it's the one whose playlists get created."),
    ("What if it can't find the song?",
     "The track may not be on TIDAL, or the title differs — Rawk On adds nothing rather than the wrong song."),
    ("Do I need a Spotify login to copy a Spotify playlist to TIDAL?",
     "No Spotify developer app or Spotify login needed."),
    ("Will syncing ever remove songs from my TIDAL playlist?",
     "Nothing is ever removed from TIDAL. Songs you added there by hand stay, and a song you **removed** on TIDAL stays removed."),
    ("How do I start a copied playlist over?",
     "If you deleted the TIDAL playlist, the next click makes a fresh copy (that's also how to start over)."),
    ("Can I switch between TIDAL and Spotify?",
     "switch between TIDAL and Spotify anytime. Each keeps its own login and its own daily playlists, so you can bounce "
     "back and forth with no re-login and nothing to reset."),
    ("Is there a secret or password in the extension?",
     "The only credential is the **client ID**, which is public by design — no secret ships in the bundle."),
    ("Why does my login stop working after I reload the extension?",
     "A pinned `key` in `manifest.config.ts` keeps the extension ID (and redirect URI) constant across reloads and machines."),
    ("The Add buttons disappeared. What now?",
     "If the page DOM changes and buttons stop appearing, the selectors live in one place per site: "
     "[`src/content/selectors.ts`](src/content/selectors.ts) (The Current) and "
     "[`src/content/spotify-selectors.ts`](src/content/spotify-selectors.ts) (Spotify)."),
]


# --- Markdown (only what the quoted passages and tables need) -----------------------------------

ITALIC = r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])"
ANCHORS = {a for a, _ in QUESTIONS.values()} | set(EXTRA)


def _link(url: str) -> str:
    if url.startswith(("http://", "https://")):
        return url
    if url.startswith("#"):
        return url if url[1:] in ANCHORS else BLOB + "README.md" + url
    path = url.split("#")[0]
    return (TREE if (ROOT / path).is_dir() else BLOB) + url


def inline(md: str) -> str:
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    s = md.replace("🤘 ", "").replace("🤘", "")
    s = re.sub(r"<(https?://[^>\s]+)>", r"[\1](\1)", s)
    s = re.sub(r"`([^`]+)`", stash, s)
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(ITALIC, r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
               lambda m: f'<a href="{html.escape(_link(html.unescape(m.group(2))))}">{m.group(1)}</a>', s)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], s)


def plain(md: str) -> str:
    s = md.replace("🤘 ", "").replace("🤘", "")
    s = re.sub(r"<(https?://[^>\s]+)>", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = s.replace("***", "").replace("**", "").replace("`", "")
    s = re.sub(ITALIC, r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def code_block(code: str, lang: str = "") -> str:
    cls = f' class="language-{lang}"' if lang else ""
    return f"<pre><code{cls}>{html.escape(code)}</code></pre>"


def sentence(md: str) -> str:
    md = md.strip().rstrip(";")
    return md if md.endswith((".", "!", "?", ")")) else md + "."


def cap(md: str) -> str:
    md = md.strip()
    return md[:1].upper() + md[1:]


def table(caption: str, heads: list[str], rows: list[list[str]], *, cls: str = "tbl stack") -> str:
    th = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in heads)
    body = "".join(
        "<tr>" + f'<th scope="row">{inline(r[0])}</th>' + "".join(f"<td>{inline(c)}</td>" for c in r[1:]) + "</tr>"
        for r in rows)
    return (f'<table class="{cls}"><caption class="sr">{html.escape(caption)}</caption>'
            f"<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>")


# --- The matcher (src/shared/match.ts, in Python, for the no-JavaScript table and the tests) ------

W = S.weights()


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("&", " and ")
    s = re.sub(r"\bfeat\.?\b.*$", " ", s)
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def title_score(want: str, cand: str) -> int:
    w, c = norm(want), norm(cand)
    if not w or not c:
        return 0
    if c == w:
        return 4
    if c.startswith(w) or w.startswith(c):
        return 3
    if w in c or c in w:
        return 2
    return 0


def artist_score(want: str, cands: list[str]) -> int:
    w = norm(want)
    cs = [norm(a) for a in cands]
    if any(a == w for a in cs):
        return 2
    if any(a and (w in a or a in w) for a in cs):
        return 1
    return 0


def album_score(want: str, cand: str) -> int:
    if not want or not cand:
        return 0
    w, c = norm(want), norm(cand)
    if not w or not c:
        return 0
    if c == w:
        return 2
    if w in c or c in w:
        return 1
    return 0


def clock_ms(t: str) -> int:
    m = re.fullmatch(r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})", t.strip())
    if not m:
        return 0
    h, mi, s = m.groups()
    return ((int(h or 0) * 60 + int(mi)) * 60 + int(s)) * 1000


def duration_score(want: int, cand: int) -> int:
    if not want or not cand:
        return 0
    d = abs(want - cand)
    return 2 if d <= W["near_ms"] else 1 if d <= W["far_ms"] else 0


def score(want: dict, cands: list[dict]) -> tuple[list[dict], int | None]:
    """Each candidate's parts and total, and the index bestMatch() would pick (None: adds nothing)."""
    rows, best, best_score, best_title = [], 0, -1.0, 0
    for i, c in enumerate(cands):
        t = title_score(want["title"], c["title"])
        a = artist_score(want["artist"], [c["artist"]])
        al = album_score(want.get("album", ""), c.get("album", ""))
        d = duration_score(clock_ms(want.get("length", "")), clock_ms(c.get("length", "")))
        total = t * W["title"] + a * W["artist"] + al * W["album"] + d * W["duration"] - i * W["rank"]
        rows.append({"title": t, "artist": a, "album": al, "length": d, "total": round(total, 3)})
        if total > best_score:
            best_score, best_title, best = total, t, i
    return rows, (best if best_title >= W["floor"] else None)


def explain(cands: list[dict], rows: list[dict], best: int | None) -> str:
    """Why the pick won, in the words demo.js uses too (site/test_site.py runs both)."""
    if best is None:
        return f"Nothing. No result's title matches well enough (a title score of {W['floor']} or more), so it adds nothing rather than the wrong song."
    c, w = cands[best], rows[best]
    others = sorted((r for i, r in enumerate(rows) if i != best), key=lambda r: -r["total"])
    if not others:
        why = "it's the only result"
    else:
        r = others[0]
        secs = lambda ms: round(ms / 1000)
        if w["title"] > r["title"]:
            why = "its title matches best"
        elif w["artist"] > r["artist"]:
            why = "its artist matches"
        elif w["album"] > r["album"]:
            why = "its album matches"
        elif w["length"] > r["length"]:
            why = f"its length is within {secs(W['near_ms'] if w['length'] == 2 else W['far_ms'])} seconds"
        else:
            why = "it came first in the search"
    return f"Picked: {c['title']} by {c['artist']}, from {c['album']}, because {why}."


PRESETS = [
    {
        "name": "Two albums, one song",
        "want": {"title": "Northern Lights", "artist": "The Lake Effect", "album": "Harbor Songs", "length": "3:41"},
        "cands": [
            {"title": "Northern Lights", "artist": "Aurora Kid", "album": "Night Drive", "length": "3:12"},
            {"title": "Northern Lights (Live)", "artist": "The Lake Effect", "album": "Live at the Pier", "length": "5:02"},
            {"title": "Northern Lights", "artist": "The Lake Effect", "album": "Harbor Songs (Deluxe)", "length": "3:52"},
            {"title": "Northern Lights", "artist": "The Lake Effect", "album": "Harbor Songs", "length": "3:40"},
        ],
    },
    {
        "name": "Not the popular one",
        "want": {"title": "Static Hearts", "artist": "Dial Tone Club", "album": "Low Signal", "length": "2:58"},
        "cands": [
            {"title": "Static Hearts", "artist": "Neon Static", "album": "Static Hearts", "length": "3:30"},
            {"title": "Static Hearts - 2019 Remaster", "artist": "Dial Tone Club", "album": "Best Of", "length": "2:59"},
            {"title": "Static Hearts", "artist": "Dial Tone Club", "album": "Low Signal", "length": "2:58"},
        ],
    },
    {
        "name": "Nothing fits",
        "want": {"title": "Wildflower Road", "artist": "Prairie Static", "album": "Demos", "length": "3:33"},
        "cands": [
            {"title": "Road Songs", "artist": "Prairie Static", "album": "Road Songs", "length": "3:31"},
            {"title": "Wild Flowers", "artist": "Prairie Static", "album": "Demos", "length": "3:33"},
        ],
    },
]


# --- Shared page parts --------------------------------------------------------------------------

CSS = (HERE / "style.css").read_text() + (HERE / "rawkon.css").read_text()
FONT = "fonts/schibsted-grotesk-latin-wght-normal.woff2"
ORG_ID = SITE + "#ry-ops"
APP_ID = SITE + "#app"
ORG = {
    "@type": "Organization", "@id": ORG_ID, "name": BRAND, "url": BRAND_URL,
    "logo": {"@type": "ImageObject", "url": SITE + "ry-ops.png", "width": 512, "height": 512},
    "sameAs": ["https://github.com/ry-ops"],
}  # fmt: skip
THEME_JS = (
    'try{var t=localStorage.getItem("theme");if(t)document.documentElement.dataset.theme=t;'
    'if(localStorage.getItem("motion")==="off")document.documentElement.classList.add("still")}catch(e){}'
    'document.documentElement.classList.add("js")'
)


def csp() -> str:
    digest = base64.b64encode(hashlib.sha256(THEME_JS.encode()).digest()).decode()
    return (
        f"default-src 'self'; script-src 'self' 'sha256-{digest}'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; font-src 'self'; connect-src https://api.github.com; object-src 'none'; "
        "frame-src 'none'; base-uri 'self'; form-action 'none'"
    )


def ld_script(graph: list[dict]) -> str:
    blob = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return '<script type="application/ld+json">' + blob.replace("</", "<\\/") + "</script>"


OG_ALT = ("Rawk On by ry-ops: a red Added pill with the horns, and today's playlist on TIDAL with Float On by Modest "
          "Mouse at the end, beside the number of stations, services, match signals and servers.")


def head(*, title: str, desc: str, url: str, depth: int, graph: list[dict], robots: str = "", demo: bool = False) -> str:
    up = "../" * depth
    css = CSS.replace("url(fonts/", f"url({up}fonts/").replace("url(horns.png)", f"url({up}horns.png)")
    robots = robots or "index, follow, max-image-preview:large, max-snippet:-1"
    demo_js = f'\n<script src="{up}demo.js" defer></script>' if demo else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="{csp()}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="{robots}">
<meta name="author" content="{BRAND}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#f2f0e9">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#181715">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME} by {BRAND}">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}og.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(OG_ALT)}">
<meta property="og:logo" content="{SITE}ry-ops.png">
<meta property="article:author" content="{BRAND_URL}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
<meta name="twitter:image" content="{SITE}og.png">
<meta name="twitter:image:alt" content="{html.escape(OG_ALT)}">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{up}ry-ops.png">
<link rel="manifest" href="{up}site.webmanifest">
<link rel="author" href="{BRAND_URL}">
<link rel="alternate" type="application/atom+xml" title="Rawk On releases" href="{up}feed.xml">
<link rel="alternate" type="text/plain" title="llms.txt" href="{up}llms.txt">
<link rel="alternate" type="application/json" title="Rawk On, as JSON" href="{up}rawk-on.json">
<link rel="preload" href="{up}{FONT}" as="font" type="font/woff2" crossorigin>
<script>{THEME_JS}</script>
{ld_script(graph)}
<style>{css}</style>
<script src="{up}site.js" defer></script>{demo_js}
</head>"""


NAV = [
    ("#add", "Tutorials", False),
    ("#match", "Matching", True),
    ("#install", "Install", False),
    ("#connect", "Setup", True),
    ("#faq", "FAQ", False),
]


def header(up: str = "") -> str:
    out = []
    for href, label, opt in NAV:
        out.append(f'<li{" class=opt" if opt else ""}><a href="{up}{href if up else href}">{label}</a></li>')
    home = up or "./"
    return f"""<body>
<a class="skip" href="#main">Skip to content</a>
{art.DEFS}
<header class="top">
<div class="wrap">
<a class="by" href="{BRAND_URL}" title="ry-ops.dev">{art.ryops("mark", "ry-ops")}</a>
<span class="sep" aria-hidden="true">/</span>
<a class="brand" href="{home}">{art.logo()}<span>{NAME}</span></a>
<nav aria-label="Main"><ul>
{chr(10).join(out)}
</ul></nav>
<a class="star" href="{REPO}" title="Star {NAME} on GitHub">{STAR}<span class="w">Star</span><span class="n" data-stars="{SLUG}"></span></a>
<button class="toggle" type="button" aria-label="Dark theme" aria-pressed="false">{art.SUN}{art.MOON}</button>
</div>
</header>"""


def share(url: str, text: str) -> str:
    u, t = quote(url, safe=""), quote(text, safe="")
    links = [
        ("X", f"https://x.com/intent/tweet?text={t}&url={u}"),
        ("LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={u}"),
        ("Bluesky", f"https://bsky.app/intent/compose?text={t}%20{u}"),
        ("Hacker News", f"https://news.ycombinator.com/submitlink?u={u}&t={t}"),
        ("Reddit", f"https://www.reddit.com/submit?url={u}&title={t}"),
    ]
    a = "".join(
        f'<a href="{html.escape(h)}" target="_blank" rel="noopener noreferrer">{n}<span class="sr"> (opens in a new tab)</span></a>'
        for n, h in links)
    return (
        f'<aside class="share" aria-label="Share this page"><span class="lbl">Share</span>{a}'
        f'<button class="copylink" type="button" data-url="{url}">Copy link</button>'
        f'<button class="native" type="button" data-url="{url}">Share…</button>'
        f'<a class="star" href="{REPO}">{STAR}Star on GitHub<span class="n" data-stars="{SLUG}"></span></a></aside>'
    )


def footer(up: str = "") -> str:
    project = [
        ("Source on GitHub", REPO),
        ("README", BLOB + "README.md"),
        ("Connect TIDAL", BLOB + "docs/setup-tidal.md"),
        ("Connect Spotify", BLOB + "docs/setup-spotify.md"),
        ("Roadmap", BLOB + "ROADMAP.md"),
        ("Privacy", up + "privacy/"),
    ]
    machine = [
        ("llms.txt", up + "llms.txt"),
        ("llms-full.txt", up + "llms-full.txt"),
        ("rawk-on.json", up + "rawk-on.json"),
        ("Releases feed", up + "feed.xml"),
        ("sitemap.xml", up + "sitemap.xml"),
    ]
    support = [(n, u) for n, u in S.sponsor_links()] + [("Report a bug", REPO + "/issues")]

    def col(title: str, links: list[tuple[str, str]]) -> str:
        lis = "".join(f'<li><a href="{h}">{t}</a></li>' for t, h in links)
        return f"<div><h2>{title}</h2><ul>{lis}</ul></div>"

    who, _ = S.icon_credit()
    return f"""<footer class="foot">
<div class="wrap">
{share(SITE, TITLE)}
<div class="cols">
<div class="me">
<a class="by big" href="{BRAND_URL}">{art.ryops("mark")}<span>ry-ops</span></a>
<p>Hi, I'm Ryan, and ry-ops is the name I make things under. I build small tools for the things I use every day and share them openly, so anyone can see how they work. Rawk On is one of my side projects: I listen to The Current, and I wanted the songs I hear to end up in my own playlists without typing them in. You'll find more of my work at <a href="{BRAND_URL}">ry-ops.dev</a>.</p>
<p>This page rebuilds itself from Rawk On's own instructions and code every time I make a change, so it always matches the latest version.</p>
</div>
{col("Project", project)}
{col("Support", support)}
{col("For machines", machine)}
</div>
<p class="legal">Rawk On by <a href="{BRAND_URL}">ry-ops</a>. The Current is a service of Minnesota Public Radio; TIDAL and Spotify are trademarks of their owners. Rawk On isn't made, endorsed or affiliated with any of them, and this site uses none of their logos. Horns icon: Metal Hand by {html.escape(who)}, from the Noun Project (CC BY). Fonts: Schibsted Grotesk, Source Serif 4 and JetBrains Mono (SIL Open Font License).</p>
</div>
</footer>
</body>
</html>
"""


# --- Facts -------------------------------------------------------------------------------------

def facts() -> list[tuple[str, int, str, str]]:
    """(value, decimals, unit, label) for the hero's row, all from the code."""
    signals = sum(1 for k in ("title", "artist", "album", "duration") if W[k])
    return [
        (str(len(S.streams())), 0, "", "stations from The Current's family"),
        ("2", 0, "", "music services: TIDAL and Spotify"),
        (str(signals), 0, "", "things it checks to pick the right song"),
        ("0", 0, "", "servers of mine your data goes through"),
    ]


OG_LABELS = ("stations", "services", "match signals", "servers of mine")


def og_facts() -> list[tuple[str, str]]:
    return [(v + u, label) for (v, _, u, _), label in zip(facts(), OG_LABELS)]


def og_stamp() -> dict:
    return {"facts": [[n, label] for n, label in og_facts()], "playlist": S.daily_name(art.STATION, art.DATE)}


# --- Landing bands -----------------------------------------------------------------------------

def band(aid: str, q: str, n: int, run: str, body: str, *, alt: bool = False) -> str:
    return (
        f'<section class="band{" alt" if alt else ""}" id="{aid}" aria-labelledby="{aid}-h">'
        f'<div class="wrap"><span class="run"><b>{n:03d}</b> / {html.escape(run)}</span>'
        f'<h2 id="{aid}-h">{html.escape(q)}</h2>{body}</div></section>'
    )


def scene(fig_cls: str, *svgs: str, cap: str = "", steps: str = "") -> str:
    fc = f'<figcaption class="sr">{html.escape(cap)}</figcaption>' if cap else ""
    data = ""
    if steps:
        dur, _ = art.STEPS[steps]
        data = f' data-steps="{steps}" data-dur="{dur:g}"'
    return f'<figure class="{fig_cls} scene" data-scene{data} id="fig-{steps}">{"".join(svgs)}{fc}</figure>' if steps else \
        f'<figure class="{fig_cls} scene" data-scene>{"".join(svgs)}{fc}</figure>'


def tutorial(name: str, wide: str, narrow: str, desc: str) -> str:
    """A scene beside its steps. Each step seeks the picture to the end of that step (site.js)."""
    dur, steps = art.STEPS[name]
    lis = []
    for i, (t, text) in enumerate(steps):
        end = steps[i + 1][0] if i + 1 < len(steps) else 1.0
        lis.append(f'<li><button type="button" data-t="{t:g}" data-end="{end:g}">{html.escape(text)}</button></li>')
    return (
        '<div class="tut">'
        + scene("routeart", wide, narrow, cap=desc, steps=name)
        + f'<div><ol class="tsteps" data-for="fig-{name}" aria-label="Steps">{"".join(lis)}</ol>'
        + f'<p class="stepbar"><button type="button" class="playall" data-for="fig-{name}">{art.PLAY} Play all</button>'
        + '<span class="live" aria-live="polite"></span></p></div></div>'
    )


def hero() -> str:
    stats = "".join(
        f'<li><b><span data-count="{v}" data-dp="{dp}">{v}</span>{u}</b><span>{html.escape(label)}</span></li>'
        for v, dp, u, label in facts())
    return f"""<section class="hero" aria-labelledby="top-h">
<div class="wrap">
<span class="run"><b>000</b> / Rawk On {S.version()} · Chrome extension · The Current → TIDAL or Spotify</span>
<h1 id="top-h">Hear it on The Current<em>.</em> Keep it, in one click.</h1>
<p class="lede">{html.escape(LEDE)}</p>
<ul class="cta">
<li><a class="btn on" href="#add">{art.PLAY}Watch how it works</a></li>
<li><a class="btn" href="{STORE}">Add to Chrome</a></li>
<li><a class="btn" href="{REPO}">{STAR}Star on GitHub<span class="n" data-stars="{SLUG}"></span></a></li>
<li><a class="btn ghost" href="#install">{art.DOWN}Install</a></li>
</ul>
<figure class="heroart scene" data-scene>
{art.hero()}
{art.hero(narrow=True)}
<figcaption class="sr">{html.escape(art.HERO_DESC)}</figcaption>
<button class="motion" type="button" aria-pressed="false">Pause motion</button>
</figure>
<ul class="facts">{stats}</ul>
<p class="lab">{art.ryops("mark")}<span>Made by <a href="{BRAND_URL}">ry-ops</a>. Free, and the code is public on GitHub. Not made or endorsed by The Current, TIDAL or Spotify.</span></p>
</div>
</section>"""


CARD_ICONS = {"Add a track": "one", "Add an hour": "hour", "The right song, not just the popular one": "match",
              "Your choice of service": "switch", "Copy a Spotify playlist to TIDAL": "copy", "Keep it in sync": "sync",
              "Resilient": "retry"}


def what() -> str:
    aid, q = QUESTIONS["What it does"]
    feats = S.features()
    S.need(all(t in CARD_ICONS for t, _ in feats), f"an icon for each feature: {[t for t, _ in feats]}")
    lis = []
    for k, (title, text) in enumerate(feats):
        lis.append(f'<li style="--i:{k}"><span class="n">{k + 1:02d}</span>{art.icon(CARD_ICONS[title])}'
                   f'<h3>{html.escape(title)}</h3><p>{inline(sentence(cap(text)))}</p></li>')
    answer = ("Rawk On is a Chrome extension I wrote. When a song I like plays on The Current, I click Add on its "
              "card on the station's playlist page, and it lands in today's playlist on TIDAL or Spotify. It can "
              "also copy a Spotify playlist to TIDAL, and later bring that copy up to date.")
    return band(aid, q, 1, "What it is",
                f'<p class="answer lede">{html.escape(answer)}</p>'
                f'<ul class="cards scene" data-scene="quiet">{"".join(lis)}</ul>', alt=True)


def add_band() -> str:
    aid, q = QUESTIONS["Use it"]
    body = (
        '<p class="answer">Open the station\'s playlist page, hover a song, and click the horns. That\'s all. '
        f"It goes into today's playlist, named like <code>{html.escape(S.daily_name(art.STATION, 'YYYY-MM-DD'))}</code>, "
        "and a song that's already there isn't added twice.</p>"
        + tutorial("add", art.add_scene(), art.add_scene(narrow=True), art.ADD_DESC)
    )
    return band(aid, q, 2, "Tutorial · one song", body)


def hour_band() -> str:
    body = (
        f'<p class="answer">Click <strong>Add hour</strong> on the hour\'s header. Every song in that hour goes, in '
        f"order, into a playlist of its own, named like <code>{html.escape(S.hour_name(art.STATION, 'YYYY-MM-DD', art.HOUR))}</code>.</p>"
        + tutorial("hour", art.hour_scene(), art.hour_scene(narrow=True), art.HOUR_DESC)
    )
    return band("hour", EXTRA["hour"], 3, "Tutorial · a whole hour", body, alt=True)


def copy_band() -> str:
    steps = "".join(f"<li>{inline(s)}</li>" for s in S.copy_steps())
    phases = "".join(f"<li><strong>{html.escape(a)}:</strong> {inline(b)}</li>" for a, b in S.copy_phases())
    body = (
        '<p class="answer">Connect TIDAL once, open any playlist on Spotify\'s web player, and click '
        "<strong>Copy to TIDAL</strong>. Rawk On reads the songs off the page, so there's no Spotify app to make and "
        "no Spotify login.</p>"
        + tutorial("copy", art.copy_scene(), art.copy_scene(narrow=True), art.COPY_DESC)
        + f'<h3 class="sub small">The steps, from the README</h3><ol class="plainlist">{steps}</ol>'
        + f'<h3 class="sub small">What happens when you click</h3><ul class="plainlist">{phases}</ul>'
    )
    return band("copy", EXTRA["copy"], 4, "Tutorial · copy to TIDAL", body)


def sync_band() -> str:
    lis = "".join(f"<li>{inline(b)}</li>" for b in S.sync_bullets())
    body = (
        f'<p class="answer">{inline(S.sync_intro().rstrip(":") + ".")} Only what\'s new is added, at the end, and '
        "nothing is ever taken away.</p>"
        + tutorial("sync", art.sync_scene(), art.sync_scene(narrow=True), art.SYNC_DESC)
        + f'<ul class="ticks">{lis}</ul>'
    )
    return band("sync", EXTRA["sync"], 5, "Tutorial · sync it later", body, alt=True)


def match_band() -> str:
    names = {"title": "Title", "artist": "Artist", "album": "Album", "duration": "Length"}
    maxes = {"title": 4, "artist": 2, "album": 2, "duration": 2}
    wl = "".join(f"<li>{names[k]}: <b>0–{maxes[k]}</b> × {W[k]:g}</li>" for k in names)
    p = PRESETS[0]
    rows, best = score(p["want"], p["cands"])
    trs = []
    for i, (c, r) in enumerate(zip(p["cands"], rows)):
        cls = ' class="win"' if i == best else ""
        pick = '<span class="pick">picked</span>' if i == best else ""
        trs.append(f"<tr{cls}><td>{html.escape(c['title'])}{pick}<br><small>{html.escape(c['artist'])} · "
                   f"{html.escape(c['album'])} · {c['length']}</small></td>"
                   f'<td class="num hide-s">{r["title"]} · {r["artist"]} · {r["album"]} · {r["length"]}</td>'
                   f'<td class="num">{r["total"]:.3f}</td></tr>')
    data = html.escape(json.dumps({"w": W, "presets": PRESETS}, ensure_ascii=False))
    fields = "".join(
        f'<label>{lab}<input name="{k}" value="{html.escape(p["want"][k])}" autocomplete="off" spellcheck="false"></label>'
        for k, lab in (("title", "Title"), ("artist", "Artist"), ("album", "Album"), ("length", "Length")))
    presets = "".join(f'<button type="button" data-i="{i}" aria-pressed="{str(i == 0).lower()}">{html.escape(x["name"])}</button>'
                      for i, x in enumerate(PRESETS))
    verdict = html.escape(explain(p["cands"], rows, best))
    body = (
        f'<p class="answer">It scores every search result on four things and takes the best. A title has to match '
        f"(a score of {W['floor']} or more), or it adds <strong>nothing</strong> rather than the wrong song. The rest "
        "breaks ties: the artist, then the album, then the length, then the search's own order.</p>"
        + f'<ul class="wtable" aria-label="What each signal can score, and what it\'s worth">{wl}</ul>'
        + f'<div class="matcher" data-matcher="{data}">'
        + '<p class="sub small" style="margin:0 0 14px;font:600 15px var(--sans)">Try it: change the song you heard and watch the pick move.</p>'
        + f'<fieldset><legend>The song on the radio</legend>{fields}</fieldset>'
        + f'<div class="presets" role="group" aria-label="Examples">{presets}</div>'
        + '<table class="scores"><caption class="sr">What the search found, and each result\'s score</caption>'
        + '<thead><tr><th scope="col">What the search found</th><th scope="col" class="hide-s">Title · artist · album · length</th>'
        + f'<th scope="col" class="num">Score</th></tr></thead><tbody>{"".join(trs)}</tbody></table>'
        + f'<p class="verdict" aria-live="polite">{verdict}</p></div>'
        + f'<p class="aside">The same scoring runs in the extension: <a href="{BLOB}src/shared/match.ts"><code>src/shared/match.ts</code></a>. '
        "This box runs a copy of it in your browser, with the weights read from that file when this page was built. "
        "The songs in the examples are made up.</p>"
    )
    return band("match", EXTRA["match"], 6, "How it matches", body)


def needs_band() -> str:
    aid, q = QUESTIONS["Prerequisites"]
    pre = S.prerequisites()
    subs = "".join(f"<li>{inline(s)}</li>" for s in S.subscription_notes())
    lis = (f"<li>{inline(pre[0])}</li>"
           f"<li>{inline(pre[1].split(':')[0])}:<ul>{subs}</ul></li>"
           f"<li>{inline(pre[2])}</li><li>Chrome, on a computer.</li>")
    body = ('<p class="answer">Chrome, a paid TIDAL or Spotify Premium account, and a free developer app on that '
            "service, which takes a few minutes to make. You need Node too if you build the newest version yourself.</p>"
            f'<ul class="plainlist">{lis}</ul>')
    return band(aid, q, 7, "Before you start", body, alt=True)


def install_band() -> str:
    aid, q = QUESTIONS["Build & load"]
    steps = "".join(f"<li>{inline(s)}</li>" for s in S.load_steps())
    body = (
        (f'<p class="answer">Two ways. <a href="{STORE}">Add to Chrome</a> installs version {STORE_V} from the Chrome Web '
         "Store, with nothing to build: it adds songs from The Current, one at a time or an hour at a time. Copy to TIDAL "
         f"and Sync are in {S.version()}, which isn't in the store yet, so for those you build it and load it yourself. "
         "That takes two commands and two clicks.</p>" if STORE_BEHIND else
         f'<p class="answer"><a href="{STORE}">Add to Chrome</a> installs version {STORE_V} from the Chrome Web Store, '
         "with nothing to build. To change the code, build it and load it yourself: two commands and two clicks.</p>")
        + f'<ul class="cta"><li><a class="btn on" href="{STORE}">Add to Chrome</a></li></ul>'
        + f'<p class="aside">Use one copy or the other, not both, or The Current\'s cards show two Add buttons. '
        "Either way, copy the redirect address from Rawk On's Settings: the store copy and one you load yourself have "
        "different addresses.</p>"
        + f'<h3 class="sub small">Build {S.version()} yourself</h3>'
        + tutorial("build", art.build_scene(), art.build_scene(narrow=True), art.BUILD_DESC)
        + code_block(f"git clone {REPO}.git\ncd rawk-on\n" + S.build_code(), "bash")
        + f'<ol class="plainlist">{steps}</ol>'
        + f'<p class="aside">{inline(S.dev_note())}</p>'
    )
    return band(aid, q, 8, "Install", body)


def connect_band() -> str:
    aid, q = QUESTIONS["Connect your music service (one-time)"]
    steps = "".join(f"<li>{inline(s)}</li>" for s in S.connect_steps())
    cols = []
    for label, md, doc in (("TIDAL", S.tidal_md(), "docs/setup-tidal.md"), ("Spotify", S.spotify_md(), "docs/setup-spotify.md")):
        g = S.guide(md)
        parts = "".join(
            f'<h4>{html.escape(k)}</h4><ol class="plainlist">{"".join(f"<li>{inline(x)}</li>" for x in v)}</ol>'
            for k, v in g.items())
        cols.append(f'<div><h3>Connect {label}</h3><p class="note">{inline(" ".join(S.guide_note(md).split()))}</p>'
                    f'{parts}<p class="aside">The whole guide: <a href="{BLOB}{doc}">{doc}</a></p></div>')
    body = (
        '<p class="answer">Once, for each service you use: make a free developer app, give it Rawk On\'s redirect '
        "address, and give Rawk On the app's client ID. Then log in.</p>"
        + tutorial("connect", art.connect_scene(), art.connect_scene(narrow=True), art.CONN_DESC)
        + f'<h3 class="sub small">The steps, from the README</h3><ol class="plainlist">{steps}</ol>'
        + f'<p class="note">{inline(S.listening_note())}</p>'
        + f'<p class="note warn">{inline("**Spotify gotcha:** " + S.spotify_gotcha())}</p>'
        + f'<details class="guides"><summary>Every step for TIDAL and for Spotify</summary><div class="cols2">{"".join(cols)}</div></details>'
    )
    return band(aid, q, 9, "One-time setup", body, alt=True)


def debug_band() -> str:
    aid, q = QUESTIONS["Debugging"]
    lead, items, rest = S.debugging()
    rows_t = [[a, b] for a, b in S.troubleshooting(S.tidal_md())]
    rows_s = [[a, b] for a, b in S.troubleshooting(S.spotify_md())]
    lis = "".join(f"<li>{inline(i)}</li>" for i in items)
    body = (
        '<p class="answer">Most problems are the redirect address or, on Spotify, the account allowlist. Here\'s what '
        "each one looks like and how to fix it.</p>"
        + '<div class="cols2"><div><h3>TIDAL</h3>'
        + table("When TIDAL doesn't work", ["What you see", "What to do"], rows_t)
        + "</div><div><h3>Spotify</h3>"
        + table("When Spotify doesn't work", ["What you see", "What to do"], rows_s)
        + "</div></div>"
        + f'<h3 class="sub small">Looking under the hood</h3><p>{inline(lead)}</p><ul class="plainlist">{lis}</ul>'
        + "".join(f"<p>{inline(p)}</p>" for p in rest)
    )
    return band(aid, q, 10, "Troubleshooting", body)


def stations_band() -> str:
    lis = "".join(f"<li><code>{html.escape(slug)}</code> · {html.escape(label)}</li>" for slug, label in S.streams())
    body = (
        f'<p class="answer">All {sum(1 for s, _ in S.streams() if s != "carbon-sound")} of The Current\'s streams, plus Carbon Sound. Each station gets its own '
        "daily playlist, so a song from The Siren doesn't end up in The Current's.</p>"
        + scene("routeart", art.stations_scene(), art.stations_scene(narrow=True),
                cap="A tuner dial visits each station and shows the playlist name it fills.")
        + f'<ul class="plainlist cols3">{lis}</ul>'
    )
    return band("stations", EXTRA["stations"], 11, "Stations", body, alt=True)


def built_band() -> str:
    aid, q = QUESTIONS["How it's built"]
    body = (
        '<p class="answer">A Manifest V3 extension in TypeScript, with no server of its own. It talks only to the '
        "music service you connect.</p>"
        + scene("routeart", art.arch_scene(), art.arch_scene(narrow=True),
                cap="Rawk On's parts and how a click moves between them.")
        + f"<p>{inline(S.how_built())}</p>"
    )
    return band(aid, q, 12, "The code", body)


def privacy_band() -> str:
    body = (
        '<p class="answer">It keeps your login and settings in your own browser and sends nothing to me: I have no '
        "server for it to send to. It talks only to the music service you connect.</p>"
        + f'<p class="note">{inline("**Privacy:** " + S.privacy_note())}</p>'
        + f'<p><a class="btn" href="privacy/">Read the privacy policy</a></p>'
    )
    return band("privacy", EXTRA["privacy"], 13, "Privacy", body, alt=True)


def browsers_band() -> str:
    aid, q = QUESTIONS["Roadmap"]
    rows = [[r[0], r[1]] for r in S.roadmap()]
    body = (
        f'<p class="answer">{inline(S.section("Roadmap").strip().split(": see")[0])}.</p>'
        + scene("routeart", art.road_scene(), art.road_scene(narrow=True), cap="A road with four stops, one for each browser.")
        + table("Where each browser stands", ["Browser", "Where it stands"], rows)
        + f'<p class="aside">The plan, in order: <a href="{BLOB}ROADMAP.md">ROADMAP.md</a></p>'
    )
    return band(aid, q, 14, "Browsers", body)


def store_band() -> str:
    aid, q = QUESTIONS["Chrome Web Store"]
    body = ((f'<p class="answer">Yes. Version {STORE_V} is in the Chrome Web Store: it adds a song or a whole hour from '
             f"The Current. Copy to TIDAL and Sync came later, so until the store has {S.version()}, the "
             '<a href="#install">install steps</a> show how to load it yourself.</p>' if STORE_BEHIND else
             f'<p class="answer">Yes. Version {STORE_V}, the newest, is in the Chrome Web Store.</p>')
            + f'<ul class="cta"><li><a class="btn on" href="{STORE}">Add to Chrome</a></li></ul>'
            f'<p class="aside">The packaging notes are in <a href="{BLOB}docs/PUBLISHING.md">docs/PUBLISHING.md</a>; '
            f'the privacy policy the listing needs is <a href="privacy/">on this site</a>.</p>')
    return band(aid, q, 15, "Chrome Web Store", body, alt=True)


def support_band() -> str:
    aid, q = QUESTIONS["Support"]
    caid, cq = QUESTIONS["Credits"]
    links = "".join(f'<li><a class="btn{" on" if i == 0 else ""}" href="{u}">{art.HEART if i == 0 else ""}{html.escape(cap(n))}</a></li>'
                    for i, (n, u) in enumerate(S.sponsor_links()))
    who, url = S.icon_credit()
    body = (
        f'<p class="answer">{inline(S.support())}</p><ul class="cta">{links}'
        f'<li><a class="btn ghost" href="{REPO}">{STAR}Star on GitHub</a></li></ul>'
        f'<h3 class="sub small" id="{caid}">{html.escape(cq)}</h3><p>{inline(S.credits())}</p>'
    )
    S.need(url.startswith("https://thenounproject.com/"), "the icon credit's link")
    return band(aid, q, 16, "Support", body)


def changes_band() -> str:
    aid, q = QUESTIONS["Changelog"]
    items = []
    for label, text in S.changelog():
        when = S.release_date(label)
        items.append(f'<li><time datetime="{when}">{when}</time><h3>{html.escape(label)}</h3><p>{inline(text)}</p></li>')
    body = (f'<p class="answer">Version {S.version()}, with Sync to TIDAL, is the newest. '
            f'Follow along with the <a href="feed.xml">releases feed</a>.</p>'
            f'<ol class="releases">{"".join(items)}</ol>')
    return band(aid, q, 17, "Changelog", body, alt=True)


def faq_band() -> str:
    items = []
    for k, (q, a) in enumerate(FAQ):
        items.append(
            f'<div class="qa" id="faq-{k + 1}"><h3 class="q">{inline(q)}</h3>'
            f'<div class="a">{inline(sentence(cap(" ".join(a.split()))))}</div></div>')
    return band("faq", EXTRA["faq"], 18, "FAQ", f'<div class="faq">{"".join(items)}</div>')


# --- JSON-LD -----------------------------------------------------------------------------------

def howtos() -> list[dict]:
    def steps_of(name: str, anchor: str) -> list[dict]:
        return [{"@type": "HowToStep", "position": i + 1, "text": t, "url": SITE + "#" + anchor}
                for i, (_, t) in enumerate(art.STEPS[name][1])]
    return [
        {"@type": "HowTo", "@id": SITE + "#howto-install", "name": "Install Rawk On in Chrome",
         "tool": [{"@type": "HowToTool", "name": "Node 20+ and npm"}, {"@type": "HowToTool", "name": "Google Chrome"}],
         "step": steps_of("build", "install")},
        {"@type": "HowTo", "@id": SITE + "#howto-connect", "name": "Connect Rawk On to TIDAL or Spotify",
         "supply": [{"@type": "HowToSupply", "name": "A paid TIDAL account or Spotify Premium"}],
         "step": steps_of("connect", "connect")},
        {"@type": "HowTo", "@id": SITE + "#howto-add", "name": "Add a song from The Current to your playlist",
         "step": steps_of("add", "add")},
        {"@type": "HowTo", "@id": SITE + "#howto-hour", "name": "Add a whole hour from The Current", "step": steps_of("hour", "hour")},
        {"@type": "HowTo", "@id": SITE + "#howto-copy", "name": "Copy a Spotify playlist to TIDAL", "step": steps_of("copy", "copy")},
        {"@type": "HowTo", "@id": SITE + "#howto-sync", "name": "Sync a copied Spotify playlist to TIDAL", "step": steps_of("sync", "sync")},
    ]


def graph() -> list[dict]:
    when = S.last_commit_date()
    return [
        {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": NAME, "inLanguage": "en", "publisher": {"@id": ORG_ID}},
        ORG,
        {
            "@type": "WebPage", "@id": SITE + "#webpage", "url": SITE, "name": TITLE, "description": DESC,
            "isPartOf": {"@id": SITE + "#website"}, "about": {"@id": APP_ID}, "inLanguage": "en",
            "primaryImageOfPage": {"@type": "ImageObject", "url": SITE + "og.png", "width": 1200, "height": 630},
            "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "ry-ops", "item": BRAND_URL},
                {"@type": "ListItem", "position": 2, "name": NAME, "item": SITE}]},
            "speakable": {"@type": "SpeakableSpecification", "cssSelector": [".hero .lede", ".answer", ".faq .a"]},
            "mentions": [
                {"@type": "RadioStation", "name": "The Current", "url": "https://www.thecurrent.org/"},
                {"@type": "Organization", "name": "TIDAL", "url": "https://tidal.com/"},
                {"@type": "Organization", "name": "Spotify", "url": "https://www.spotify.com/"},
                {"@type": "SoftwareApplication", "name": "Google Chrome"},
                {"@type": "Thing", "name": "OAuth 2.0 with PKCE"},
            ],
            "dateModified": when, "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
        },
        {
            "@type": "SoftwareApplication", "@id": APP_ID, "name": NAME, "description": DESC,
            "applicationCategory": "BrowserApplication", "applicationSubCategory": "Chrome extension",
            "operatingSystem": "Any desktop OS with Google Chrome", "softwareVersion": S.version(),
            "softwareRequirements": "Google Chrome; a paid TIDAL account or Spotify Premium; Node 20+ to build the newest version",
            "downloadUrl": REPO, "installUrl": STORE, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "isAccessibleForFree": True, "featureList": [t for t, _ in S.features()], "image": SITE + "og.png",
            "url": SITE, "sameAs": [REPO, STORE], "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
        },
        {
            "@type": "SoftwareSourceCode", "@id": SITE + "#source", "name": NAME, "codeRepository": REPO,
            "programmingLanguage": ["TypeScript"], "runtimePlatform": "Chrome Manifest V3, built with Vite and CRXJS",
            "targetProduct": {"@id": APP_ID}, "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID},
        },
        {
            "@type": "ItemList", "@id": SITE + "#stations", "name": "The stations Rawk On works with",
            "numberOfItems": len(S.streams()),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": label, "url": SITE + "#stations"}
                                for i, (_, label) in enumerate(S.streams())],
        },
        {
            "@type": "FAQPage", "@id": SITE + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(sentence(cap(a)))},
                 "url": SITE + f"#faq-{k + 1}"}
                for k, (q, a) in enumerate(FAQ)],
        },
    ] + howtos()


# --- Pages -------------------------------------------------------------------------------------

def landing() -> str:
    return (
        head(title=TITLE, desc=DESC, url=SITE, depth=0, graph=graph(), demo=True)
        + header()
        + '<main id="main">'
        + hero() + what() + add_band() + hour_band() + copy_band() + sync_band() + match_band() + needs_band()
        + install_band() + connect_band() + debug_band() + stations_band() + built_band() + privacy_band()
        + browsers_band() + store_band() + support_band() + changes_band() + faq_band()
        + "</main>" + footer()
    )


PERM_WHY = {
    "storage": "to keep your client ID, your login tokens, your settings and the playlist lists below, in your browser.",
    "identity": "to open the TIDAL or Spotify login window through Chrome's own sign-in API.",
    "webNavigation": "to finish a TIDAL login in a normal tab: TIDAL's login page blocks Chrome's login window, so Rawk On "
                     "opens it in a tab and watches for the one redirect back to its own address.",
}
HOST_WHY = {
    "thecurrent.org": "to read the playlist page you're looking at and show the Add buttons. Nothing is sent to The Current.",
    "carbonsound.fm": "the same, on Carbon Sound's playlist page.",
    "openapi.tidal.com": "TIDAL's API: search, and adding songs to your playlists.",
    "auth.tidal.com": "TIDAL's login.",
    "login.tidal.com": "TIDAL's login page.",
    "api.spotify.com": "Spotify's API: search, and adding songs to your playlists.",
    "accounts.spotify.com": "Spotify's login.",
    "open.spotify.com": ("to show Copy to TIDAL on playlist pages, and when you click it, read that playlist's titles, "
                         "artists, albums and lengths off the page. Nothing is sent to Spotify, and no Spotify login is used."),
}
KEY_WHY = {
    "rawkOnSettings": "which service is active, and your client ID for each.",
    "tidalTokens": "your TIDAL login (access and refresh tokens).",
    "spotifyTokens": "your Spotify login (access and refresh tokens).",
    "dailyPlaylists": "the IDs of today's playlists, so a song isn't added twice. Settings → Clear cached playlists empties it.",
    "copiedPlaylists": ("for Copy to TIDAL: each Spotify playlist you copied, the TIDAL playlist it went to, and the "
                        "TIDAL songs it matched and added, so the next sync adds only what's new."),
}


def privacy_hosts() -> list[str]:
    hosts = []
    for h in S.manifest_list("host_permissions") + S.content_matches():
        m = re.match(r"https://(?:www\.)?([^/]+)/", h)
        S.need(m, f"a host in {h}")
        if m.group(1) not in hosts:
            hosts.append(m.group(1))
    return hosts


def privacy_page() -> str:
    perms = S.manifest_list("permissions")
    hosts = privacy_hosts()
    keys = S.storage_keys()
    S.need(set(perms) <= set(PERM_WHY), f"a reason for every permission: {perms}")
    S.need(set(hosts) <= set(HOST_WHY), f"a reason for every host: {hosts}")
    S.need(set(keys) <= set(KEY_WHY), f"a reason for every storage key: {keys}")
    when = S.last_commit_date()
    p_rows = "".join(f"<tr><th scope=row><code>{p}</code></th><td>{html.escape(PERM_WHY[p])}</td></tr>" for p in perms)
    h_rows = "".join(f"<tr><th scope=row><code>{h}</code></th><td>{html.escape(HOST_WHY[h])}</td></tr>" for h in hosts)
    k_rows = "".join(f"<tr><th scope=row><code>{k}</code></th><td>{html.escape(KEY_WHY[k])}</td></tr>" for k in keys)
    url = PRIVACY
    graph = [
        {"@type": "WebPage", "@id": url, "url": url, "name": "Rawk On privacy policy", "isPartOf": {"@id": SITE + "#website"},
         "about": {"@id": APP_ID}, "dateModified": when, "publisher": {"@id": ORG_ID}},
        {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": NAME, "publisher": {"@id": ORG_ID}}, ORG,
    ]
    body = f"""<main id="main"><section class="hero slim"><div class="wrap"><span class="run"><b>000</b> / Privacy · Rawk On {S.version()}</span>
<h1>Rawk On's privacy policy<em>.</em></h1>
<p class="lede">Rawk On runs in your browser. I have no server for it, no accounts and no analytics. What it keeps stays in your browser, and it talks only to the music service you connect.</p>
<p class="aside">Updated {when}, from the code of version {S.version()}. This page is rebuilt from the extension's own manifest and code on every change, so it lists every permission and every place your data goes.</p>
</div></section>
<section class="band"><div class="wrap doc">
<h2>What it keeps, in your browser</h2>
<p>Everything below is in Chrome's local extension storage (<code>chrome.storage.local</code>), on your computer. None of it is sent to me.</p>
{table_raw("What Rawk On keeps", ["Name", "What it is"], k_rows)}
<p>Your client ID is the developer app's public ID; it isn't a secret. Logins use OAuth with PKCE, the sign-in flow made for apps that can't keep a secret, so no password or secret is ever stored.</p>
<h2>What it doesn't collect</h2>
<p>No analytics, no crash reports, no advertising IDs and no tracking scripts. Rawk On doesn't sell or share anything.</p>
<h2>Where it connects</h2>
<p>Only to the sites below, and only for the reason given. TIDAL's and Spotify's own privacy policies cover what you do on their services.</p>
{table_raw("Where Rawk On connects, and why", ["Site", "Why"], h_rows)}
<h2>The permissions it asks Chrome for</h2>
{table_raw("Rawk On's permissions", ["Permission", "Why"], p_rows)}
<h2>Removing your data</h2>
<p>Log out in Settings to delete a service's login, or remove the extension to delete everything it kept. You can also take away Rawk On's access in your TIDAL or Spotify account settings.</p>
<h2>Questions</h2>
<p>Open an issue on <a href="{REPO}/issues">the GitHub repository</a>.</p>
</div></section></main>"""
    return (head(title="Rawk On privacy policy", desc="What Rawk On keeps, where it connects and why, from its own code.",
                 url=url, depth=1, graph=graph)
            + header("../") + body + footer("../"))


def table_raw(caption: str, heads: list[str], rows: str) -> str:
    th = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in heads)
    return (f'<table class="tbl stack"><caption class="sr">{html.escape(caption)}</caption>'
            f"<thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table>")


def page_404() -> str:
    page = (
        head(title="Page not found · Rawk On", desc="This page isn't on the Rawk On site.",
             url=SITE + "404.html", depth=0,
             graph=[{"@type": "WebPage", "@id": SITE + "404.html", "url": SITE + "404.html",
                     "name": "Page not found", "isPartOf": {"@id": SITE + "#website"}, "publisher": {"@id": ORG_ID}},
                    {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": NAME, "publisher": {"@id": ORG_ID}}, ORG],
             robots="noindex")
        + header()
        + '<main id="main"><section class="hero slim"><div class="wrap"><span class="run"><b>404</b> / Dead air</span>'
          '<h1>Dead air.</h1><p class="lede">The page you asked for isn\'t on this site. The music\'s back on the home page.</p>'
          f'<ul class="cta"><li><a class="btn on" href="{SITE}">Back to Rawk On</a></li>'
          f'<li><a class="btn" href="{SITE}#faq">FAQ</a></li></ul></div></section></main>'
        + footer()
    )
    page = re.sub(r'(href|src)="(?!https?:|#|data:)(?:\./)?([^"]*)"', lambda m: f'{m.group(1)}="{SITE}{m.group(2)}"', page)
    page = re.sub(r'(href|src)="#(?!main)([^"]+)"', lambda m: f'{m.group(1)}="{SITE}#{m.group(2)}"', page)
    return page.replace("url(fonts/", f"url({SITE}fonts/").replace("url(horns.png)", f"url({SITE}horns.png)")


# --- Machine-readable files --------------------------------------------------------------------

def llms_txt() -> str:
    return "\n".join([
        f"# {NAME}", "",
        f"> {plain(S.tagline())} {plain(S.tagline_more())}", "",
        f"Made by ry-ops ({BRAND_URL}). Version {S.version()}. A Chrome Manifest V3 extension in TypeScript. In the "
        f"Chrome Web Store ({STORE}) at version {STORE_V}; for Copy to TIDAL and Sync, build {S.version()} "
        f"(npm install, npm run build) and load dist/ unpacked. Needs a paid TIDAL account "
        f"or Spotify Premium, and a developer app on that service. Works with {len(S.streams())} stations from The "
        f"Current's family. Matches on title, artist, album and length; adds nothing when no title matches. No server, "
        f"no analytics. Not affiliated with The Current, TIDAL or Spotify.", "",
        "## Pages", "",
        f"- [{NAME}]({SITE}): what it is, animated tutorials (add a song, add an hour, copy a Spotify playlist to TIDAL, "
        "sync it), how matching works (try it), install, one-time setup, troubleshooting, stations, how it's built, "
        "privacy, browsers, support, changelog, FAQ",
        f"- [Privacy policy]({PRIVACY})",
        f"- [Everything in one file]({SITE}llms-full.txt)",
        f"- [Rawk On as JSON]({SITE}rawk-on.json)",
        f"- [Releases feed]({SITE}feed.xml)", "",
        "## Links", "",
        f"- [Source]({REPO})",
        f"- [README]({BLOB}README.md)",
        f"- [Connect TIDAL]({BLOB}docs/setup-tidal.md)",
        f"- [Connect Spotify]({BLOB}docs/setup-spotify.md)",
        f"- [Roadmap]({BLOB}ROADMAP.md)",
        f"- [ry-ops]({BRAND_URL})", "",
    ])


def llms_full() -> str:
    out = [llms_txt(), "", "## README", "", S.strip_html(S.sections()[0] + "\n" + S.readme().split("## What it does", 1)[1].split("<!-- org-footer -->")[0]).strip(), "",
           "## docs/setup-tidal.md", "", S.tidal_md().strip(), "",
           "## docs/setup-spotify.md", "", S.spotify_md().strip(), "",
           "## ROADMAP.md", "", S.roadmap_md().strip(), "",
           "## Tutorials", ""]
    for name, (_, steps) in art.STEPS.items():
        out.append(f"### {name}\n" + "\n".join(f"{i + 1}. {t}" for i, (_, t) in enumerate(steps)) + "\n")
    out += ["## FAQ", ""]
    out += [f"Q: {plain(q)}\nA: {plain(sentence(cap(a)))}\n" for q, a in FAQ]
    return "\n".join(out)


def rawkon_json() -> str:
    data = {
        "name": NAME, "url": SITE, "source": REPO, "version": S.version(), "privacy": PRIVACY,
        "by": {"name": BRAND, "url": BRAND_URL},
        "summary": plain(S.tagline()), "platform": "Chrome Manifest V3 extension",
        "chrome_web_store": {"url": STORE, "version": STORE_V},
        "install": f"Add to Chrome from the Chrome Web Store ({STORE_V}), or for {S.version()}: npm install && npm run build, "
                   "then Load unpacked dist/ in chrome://extensions",
        "services": ["TIDAL", "Spotify"], "needs": [plain(p) for p in S.prerequisites()],
        "features": [{"name": t, "what": plain(x)} for t, x in S.features()],
        "stations": [{"slug": s, "name": n} for s, n in S.streams()],
        "playlist_names": {"daily": S.daily_name(art.STATION, "YYYY-MM-DD"),
                           "hour": S.hour_name(art.STATION, "YYYY-MM-DD", art.HOUR)},
        "matching": {"weights": {k: W[k] for k in ("title", "artist", "album", "duration")}, "rank_penalty": W["rank"],
                     "title_floor": W["floor"], "length_close_ms": W["near_ms"], "length_near_ms": W["far_ms"]},
        "permissions": S.manifest_list("permissions"), "hosts": privacy_hosts(), "storage": S.storage_keys(),
        "browsers": [{"browser": plain(a), "status": plain(b)} for a, b in S.roadmap()],
        "changelog": [{"version": v, "date": S.release_date(v), "notes": plain(t)} for v, t in S.changelog()],
        "support": [{"name": n, "url": u} for n, u in S.sponsor_links()],
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def feed() -> str:
    entries = []
    for label, text in S.changelog():
        when = S.release_date(label)
        eid = SITE + "#changes-" + re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
        entries.append(
            f"<entry><title>{html.escape(NAME + ' ' + label)}</title><id>{eid}</id>"
            f'<link href="{SITE}#changes"/><updated>{when}T00:00:00Z</updated>'
            f'<content type="html">{html.escape(inline(text))}</content></entry>')
    latest = S.release_date(S.changelog()[0][0])
    return ('<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">'
            f"<title>Rawk On releases</title><id>{SITE}feed.xml</id>"
            f'<link rel="self" href="{SITE}feed.xml"/><link href="{SITE}"/>'
            f"<updated>{latest}T00:00:00Z</updated><author><name>ry-ops</name><uri>{BRAND_URL}</uri></author>"
            + "".join(entries) + "</feed>\n")


def manifest() -> str:
    return json.dumps({
        "name": "Rawk On", "short_name": "Rawk On", "description": DESC,
        "start_url": "./", "scope": "./", "display": "browser",
        "background_color": "#f2f0e9", "theme_color": "#f2f0e9",
        "icons": [{"src": "ry-ops.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "favicon.svg", "sizes": "any", "type": "image/svg+xml"}],
    }, indent=2) + "\n"


def sitemap() -> str:
    when = S.last_commit_date()
    urls = "".join(f"<url><loc>{u}</loc><lastmod>{when}</lastmod></url>" for u in (SITE, PRIVACY))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'


def favicon() -> str:
    """The extension's horns, black on the light theme and light on the dark one."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
            '<style>@media (prefers-color-scheme:dark){image{filter:invert(1)}}</style>'
            f'<image href="{art.HORNS_URI}" width="200" height="200"/></svg>\n')


# --- Social card -------------------------------------------------------------------------------

def draw_og() -> None:
    svg = art.social_card(og_facts()).encode()
    out = HERE / "og.png"
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run([rsvg, "-w", "1200", "-h", "630", "-o", str(out)], input=svg, check=True)
    else:
        import ctypes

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
        h = lib.rsvg_handle_new_from_data(svg, len(svg), None)
        assert h, "librsvg couldn't read the social card"
        surf = cairo.cairo_image_surface_create(0, 1200, 630)
        assert lib.rsvg_handle_render_document(h, cairo.cairo_create(surf), ctypes.byref(Rect(0, 0, 1200, 630)), None)
        assert cairo.cairo_surface_write_to_png(surf, str(out).encode()) == 0
    (HERE / "og.json").write_text(json.dumps(og_stamp()) + "\n")


# --- Build -------------------------------------------------------------------------------------

def build(out: Path) -> None:
    secs = S.sections()[1]
    unknown = [k for k in secs if k not in QUESTIONS]
    S.need(not unknown, f"README has sections the site doesn't show: {unknown} (add them to QUESTIONS in site/build.py)")
    S.ui_check()
    if out.exists():
        shutil.rmtree(out)
    (out / "privacy").mkdir(parents=True)
    files = {
        "index.html": landing(),
        "privacy/index.html": privacy_page(),
        "404.html": page_404(),
        "llms.txt": llms_txt(),
        "llms-full.txt": llms_full(),
        "rawk-on.json": rawkon_json(),
        "feed.xml": feed(),
        "site.webmanifest": manifest(),
        "sitemap.xml": sitemap(),
        "robots.txt": f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n",
        "favicon.svg": favicon(),
        ".nojekyll": "",
    }
    for name, text in files.items():
        (out / name).write_text(text)
    for name in ("site.js", "demo.js", "og.png", "ry-ops.png"):
        shutil.copy(HERE / name, out / name)
    (out / "horns.png").write_bytes(S.icon_png())
    shutil.copytree(HERE / "fonts", out / "fonts")


if __name__ == "__main__":
    if sys.argv[1:] == ["--og"]:
        draw_og()
        print("drew", HERE / "og.png")
    else:
        dest = Path(sys.argv[1]) if sys.argv[1:] else ROOT / "_site"
        build(dest)
        print("built", dest)
