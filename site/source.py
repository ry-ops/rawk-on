"""Read Rawk On's repository for the site.

Everything the site states comes through here: the README, the two setup guides
(docs/setup-tidal.md, docs/setup-spotify.md), ROADMAP.md, package.json, manifest.config.ts and
the extension's own TypeScript. The TypeScript isn't run: the constants the site shows (the
stations, the scoring weights, the playlist names, the scopes, the storage keys, the words on the
buttons and toasts) are read out of the source text with patterns that must match exactly once.

If something this reads moves or is renamed, need() stops the build and names it, so the site
can't quietly ship a gap or a stale fact.
"""

from __future__ import annotations

import json
import re
import subprocess
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SourceError(SystemExit):
    pass


def need(cond: object, what: str) -> None:
    if not cond:
        raise SourceError(f"site/source.py: couldn't read {what} from the repository")


@cache
def text(rel: str) -> str:
    p = ROOT / rel
    need(p.exists(), rel)
    return p.read_text()


def readme() -> str:
    return text("README.md")


def tidal_md() -> str:
    return text("docs/setup-tidal.md")


def spotify_md() -> str:
    return text("docs/setup-spotify.md")


def roadmap_md() -> str:
    return text("ROADMAP.md")


def corpus() -> str:
    """Every doc the site quotes, for the tests that check a quote is really there."""
    return "\n".join((readme(), tidal_md(), spotify_md(), roadmap_md()))


def code(rel: str) -> str:
    return text("src/" + rel)


def one(pattern: str, src: str, what: str, flags: int = 0) -> re.Match:
    found = list(re.finditer(pattern, src, flags))
    need(len(found) == 1, what)
    return found[0]


# --- Markdown structure ------------------------------------------------------------------------

def split_sections(md: str, level: int = 2) -> tuple[str, dict[str, str]]:
    parts = re.split(rf"(?m)^{'#' * level} (.+)$", md)
    intro, rest = parts[0], parts[1:]
    return intro, {rest[i].strip(): rest[i + 1].strip() for i in range(0, len(rest), 2)}


@cache
def sections() -> tuple[str, dict[str, str]]:
    body = readme().split("<!-- org-footer -->")[0]
    intro, secs = split_sections(body)
    need(len(secs) >= 6, "the README's sections")
    return intro, secs


def section(name: str, md: str | None = None, what: str = "README") -> str:
    secs = split_sections(md)[1] if md is not None else sections()[1]
    need(name in secs, f"{what} section '## {name}'")
    return secs[name]


def table(md: str, n: int = 0) -> list[list[str]]:
    """The nth Markdown table in md, as rows of cells (header row dropped)."""
    tables = re.findall(r"((?:^\|.*\|[ \t]*\n?)+)", md, re.M)
    need(len(tables) > n, f"table {n + 1}")
    rows = [r.strip() for r in tables[n].strip().splitlines()]
    out = []
    for r in rows[2:]:
        cells = re.split(r"(?<!\\)\|", r.strip().strip("|"))
        out.append([c.strip().replace("\\|", "|") for c in cells])
    return out


def bullets(md: str) -> list[str]:
    """Top-level "- " items, each joined onto one line."""
    out: list[str] = []
    for line in md.splitlines():
        if line.startswith("- "):
            out.append(line[2:].strip())
        elif out and line.startswith("  ") and not line.strip().startswith("- "):
            out[-1] += " " + line.strip()
        elif out and line.startswith("  - "):
            out[-1] += " " + line.strip()
    return out


def numbered(md: str) -> list[str]:
    """Top-level "1. " items, each joined onto one line (continuations and sub-bullets folded in)."""
    out: list[str] = []
    for line in md.splitlines():
        m = re.match(r"^\d+\. (.*)", line)
        if m:
            out.append(m.group(1).strip())
        elif out and line.startswith("   ") and line.strip():
            out[-1] += " " + line.strip()
    return out


def lead_split(item: str) -> tuple[str, str]:
    """'**Add a track** — hover…' -> ('Add a track', 'hover…')."""
    m = re.match(r"\*\*(.+?)\*\*\s+[—–-]\s+(.*)", item)
    need(m, f"a bold lead on: {item[:40]}")
    return m.group(1), m.group(2)


# --- README facts ------------------------------------------------------------------------------

def tagline() -> str:
    m = one(r"<p align=\"center\"><b>(.+?)</b>\s*(.+?)</p>", sections()[0], "the README's tagline")
    return m.group(1).strip()


def tagline_more() -> str:
    m = one(r"<p align=\"center\"><b>(.+?)</b>\s*(.+?)</p>", sections()[0], "the README's tagline")
    return m.group(2).strip()


def features() -> list[tuple[str, str]]:
    items = [lead_split(b) for b in bullets(section("What it does"))]
    need(len(items) >= 5, "the README's What it does list")
    return items


def how_built() -> str:
    paras = [p.strip() for p in re.split(r"\n\s*\n", section("How it's built")) if p.strip()]
    prose = [p for p in paras if not p.startswith(("<", ">"))]
    need(prose, "How it's built")
    return prose[0]


def privacy_note() -> str:
    m = one(r"(?m)^> \*\*Privacy:\*\* (.+)$", section("How it's built"), "the README's privacy note")
    return m.group(1).strip()


def prerequisites() -> list[str]:
    return bullets(section("Prerequisites"))


def subscription_notes() -> list[str]:
    body = section("Prerequisites")
    return [m.strip() for m in re.findall(r"(?m)^  - (.+)$", body)]


def build_code() -> str:
    m = one(r"```bash\n(.+?)```", section("Build & load"), "the build commands", re.S)
    return m.group(1).strip()


def load_steps() -> list[str]:
    return numbered(section("Build & load"))


def dev_note() -> str:
    m = one(r"(?m)^\((`npm run dev`.+?)\)$", section("Build & load"), "the dev-server note")
    return m.group(1)


def connect_steps() -> list[str]:
    steps = numbered(section("Connect your music service (one-time)"))
    need(len(steps) == 5, "the five Connect steps")
    return steps


def listening_note() -> str:
    m = one(r"(?m)^> (Log in with your \*\*listening\*\* account.+)$", section("Connect your music service (one-time)"),
            "the listening-account note")
    return m.group(1).strip()


def spotify_gotcha() -> str:
    m = one(r"(?m)^\*\*Spotify gotcha:\*\* (.+)$", section("Connect your music service (one-time)"), "the Spotify gotcha")
    return m.group(1).strip()


def use_section() -> tuple[str, dict[str, str]]:
    return split_sections(section("Use it"), 3)


def use_bullets() -> list[str]:
    return bullets(use_section()[0])


def copy_steps() -> list[str]:
    return numbered(use_section()[1]["Copy a Spotify playlist to TIDAL"])


def copy_phases() -> list[tuple[str, str]]:
    body = use_section()[1]["Copy a Spotify playlist to TIDAL"]
    return [lead_split(b) for b in bullets(body.split("What happens:")[1])]


def sync_intro() -> str:
    body = use_section()[1]["Sync it later"]
    return re.split(r"\n\s*\n", body.strip())[0].strip()


def sync_bullets() -> list[str]:
    return bullets(use_section()[1]["Sync it later"])


def maintenance_note() -> str:
    m = one(r"(?m)^\*\*Maintenance:\*\* (.+)$", section("Use it"), "the maintenance note")
    return m.group(1).strip()


def debugging() -> tuple[str, list[str], list[str]]:
    body = section("Debugging")
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    lead = paras[0]
    items = bullets(body)
    rest = [p for p in paras[1:] if not p.startswith("- ")]
    return lead, items, rest


def store_note() -> str:
    return section("Chrome Web Store").strip()


def store_url() -> str:
    """The listing link, from the README's Chrome Web Store section."""
    return one(r"\[Chrome Web Store\]\((https://chromewebstore\.google\.com/detail/[^)\s]+)\)",
               section("Chrome Web Store"), "the store link").group(1)


def store_version() -> str:
    """The version the store has now. Change it in the README when the store updates."""
    return one(r"The store has version \*\*([\d.]+)\*\*", section("Chrome Web Store"), "the store version").group(1)


def support() -> str:
    return section("Support").strip()


def credits() -> str:
    return section("Credits").strip()


def changelog() -> list[tuple[str, str]]:
    out = re.findall(r"(?m)^\*\*(v[\d.x–-]+)\*\* — (.+)$", section("Changelog"))
    need(len(out) >= 3, "the changelog entries")
    return out


@cache
def git(*args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def release_date(label: str) -> str:
    """The day package.json first carried the version a changelog line names ('v1.1.0–1.1.1' is
    1.1.0's day, 'v1.0.x' is the first commit's). Needs the full history (fetch-depth: 0)."""
    m = re.match(r"v(\d+)\.(\d+)\.(\d+|x)", label)
    need(m, f"a version in the changelog label {label}")
    ver = f"{m.group(1)}.{m.group(2)}.{0 if m.group(3) == 'x' else m.group(3)}"
    bumps = git("log", "--format=%cs", "-S", f'"version": "{ver}"', "--", "package.json").splitlines()
    if bumps:
        return bumps[-1]
    first = git("log", "--reverse", "--format=%cs").splitlines()
    return first[0] if first and ver.endswith(".0.0") else ""


def last_commit_date() -> str:
    """The day of the last commit, so two builds of one commit are identical."""
    d = git("log", "-1", "--format=%cs")
    need(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d or ""), "the last commit's date (git log)")
    return d


def strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s)


# --- Setup guides ------------------------------------------------------------------------------

def guide(md: str) -> dict[str, list[str]]:
    """'## 1. Open the extension's Settings' -> its numbered steps (or bullets)."""
    out = {}
    for name, body in split_sections(md)[1].items():
        if name == "Troubleshooting":
            continue
        out[re.sub(r"^\d+\.\s*", "", name)] = numbered(body) or bullets(body)
    return out


def guide_note(md: str) -> str:
    m = one(r"(?ms)^> \*\*(.+?)(?=\n\n|\n##)", md, "a guide's requirement note")
    return re.sub(r"\n>\s?", "\n", "**" + m.group(1)).strip()


def troubleshooting(md: str) -> list[list[str]]:
    return table(split_sections(md)[1]["Troubleshooting"])


def roadmap() -> list[list[str]]:
    rows = table(section("Where it stands today", roadmap_md(), "ROADMAP.md"))
    need(len(rows) == 4, "the four browsers in ROADMAP.md")
    return rows


def roadmap_intro() -> str:
    return split_sections(roadmap_md())[0].split("\n", 1)[1].strip()


# --- The code ----------------------------------------------------------------------------------

@cache
def version() -> str:
    v = json.loads(text("package.json"))["version"]
    m = one(r"(?m)^\s*version: '([\d.]+)',", text("manifest.config.ts"), "the manifest version")
    need(m.group(1) == v, "the same version in package.json and manifest.config.ts")
    return v


def manifest_list(key: str) -> list[str]:
    m = one(rf"(?ms)^  {key}: \[(.*?)\]", text("manifest.config.ts"), f"the manifest's {key}")
    return re.findall(r"'([^']+)'", m.group(1))


def content_matches() -> list[str]:
    src = text("manifest.config.ts")
    out = []
    for block in re.findall(r"matches: \[(.*?)\]", src, re.S):
        out += re.findall(r"'([^']+)'", block)
    need(len(out) >= 3, "the content scripts' pages")
    return out


def extension_id() -> str:
    return one(r"permanent extension ID \(([a-p]{32})\)", text("manifest.config.ts"), "the pinned extension ID").group(1)


def manifest_description() -> str:
    m = one(r"description:\s*\n?\s*'(.+?)',", text("manifest.config.ts"), "the manifest description", re.S)
    return m.group(1)


@cache
def streams() -> list[tuple[str, str]]:
    m = one(r"const KNOWN_STREAMS[^{]*\{(.*?)\n\}", code("shared/streams.ts"), "KNOWN_STREAMS", re.S)
    out = []
    for line in m.group(1).strip().splitlines():
        mm = re.match(r"""\s*'?([\w-]+)'?:\s*(['"])(.*)\2,?\s*$""", line)
        need(mm, f"a stream line: {line.strip()}")
        out.append((mm.group(1), mm.group(3)))
    need(len(out) >= 10, "the stations in KNOWN_STREAMS")
    return out


def scopes(service: str) -> list[str]:
    src = code("shared/config.ts")
    m = one(rf"export const {service} = \{{.*?scopes: \[(.*?)\]", src, f"{service}'s scopes", re.S)
    return re.findall(r"'([^']+)'", m.group(1))


def playlist_formats() -> tuple[str, str]:
    src = code("shared/config.ts")
    d = one(r"dailyPlaylistName\([^)]*\): string \{\s*return `([^`]+)`", src, "the daily playlist name").group(1)
    h = one(r"hourPlaylistName\([^)]*\): string \{\s*return `([^`]+)`", src, "the hour playlist name").group(1)
    return d, h


def daily_name(label: str, date: str) -> str:
    d, _ = playlist_formats()
    return d.replace("${streamLabel}", label).replace("${isoDate}", date)


def hour_name(label: str, date: str, hour: str) -> str:
    _, h = playlist_formats()
    return h.replace("${streamLabel}", label).replace("${isoDate}", date).replace("${hourLabel}", hour)


@cache
def weights() -> dict:
    """The scoring in src/shared/match.ts: what each signal can score, what it's worth, and the
    title floor below which nothing is added."""
    src = code("shared/match.ts")
    total = one(r"const total =(.*?)\n\s*if \(total", src, "bestMatch's total", re.S).group(1)
    total = re.sub(r"//.*", "", total)
    w = {
        "title": float(one(r"ts \* ([\d.]+)", total, "the title weight").group(1)),
        "artist": float(one(r"artistScore\([^)]*\) \* ([\d.]+)", total, "the artist weight").group(1)),
        "album": 1.0 if re.search(r"\+\s*albumScore\([^)]*\)\s*\+", total) else 0.0,
        "duration": float(one(r"durationScore\([^)]*\) \* ([\d.]+)", total, "the length weight").group(1)),
        "rank": float(one(r"c\.rank \* ([\d.]+)", total, "the rank penalty").group(1)),
        "floor": int(one(r"if \(bestTitle < (\d+)\) return null", src, "the title floor").group(1)),
        "near_ms": int(one(r"if \(diff <= ([\d_]+)\) return 2", src, "the close length").group(1).replace("_", "")),
        "far_ms": int(one(r"if \(diff <= ([\d_]+)\) return 1", src, "the near length").group(1).replace("_", "")),
    }
    need(w["album"] == 1.0, "albumScore added at weight 1")
    return w


def storage_keys() -> list[str]:
    keys = [
        one(r"const KEY = '([^']+)'", code("shared/settings.ts"), "the settings key").group(1),
        one(r"const TOKEN_KEY = '([^']+)'", code("background/tidal-provider.ts"), "TIDAL's token key").group(1),
        one(r"const TOKEN_KEY = '([^']+)'", code("background/spotify-provider.ts"), "Spotify's token key").group(1),
        one(r"get\('(dailyPlaylists)'\)", code("background/storage.ts"), "the daily playlist cache key").group(1),
        one(r"get\('(copiedPlaylists)'\)", code("background/storage.ts"), "the copied playlist links key").group(1),
    ]
    return keys


def playlist_access() -> str:
    return one(r"accessType: '(\w+)'", code("background/tidal-provider.ts"), "the TIDAL playlist access type").group(1)


# Words the pictures draw, each checked against the code that shows them, so the site never shows
# a label the extension doesn't.
UI = {
    "add": ("content/ui.ts", "pill('Add')"),
    "adding": ("content/ui.ts", "pill('Adding…', { spinner: true })"),
    "added": ("content/ui.ts", "pill('Added ✓')"),
    "already": ("content/ui.ts", "pill('Already')"),
    "add_hour": ("content/ui.ts", "pill('Add hour')"),
    "hour_adding": ("content/main.ts", "`Adding 0/${tracks.length}…`"),
    "hour_done": ("content/main.ts", "`Added ${res.added}/${res.total}`"),
    "toast_added": ("content/main.ts", "`Added <strong>${res.matchedTitle ?? track.title}</strong> to ${getServiceLabel()} · ${secs}s${open}`"),
    "toast_dupe": ("content/main.ts", "`Already in today’s playlist: <strong>${track.title}</strong>`"),
    "toast_hour": ("content/main.ts", "`Added <strong>${res.added} of ${res.total}</strong> from ${hourLabel}`"),
    "reading": ("content/spotify.ts", "`Reading ${read}${exp ? `/${exp}` : ''}…`"),
    "matching": ("content/spotify.ts", "msg.phase === 'matching' ? 'Matching' : 'Adding'"),
    "sync": ("content/spotify.ts", "linked ? 'Sync to TIDAL' : 'Copy to TIDAL'"),
    "sync_added": ("content/spotify.ts", "`Added ${res.added} new`"),
    "up_to_date": ("content/spotify.ts", "'Up to date'"),
    "sync_head": ("content/spotify.ts", "`Added ${res.added} new song${res.added === 1 ? '' : 's'} to `"),
    "sync_there": ("content/spotify.ts", "`${res.alreadyThere} already there`"),
    "copied": ("content/spotify.ts", "`Copied ${res.added}/${res.total}`"),
    "panel_head": ("content/spotify.ts", "`${res.added} of ${res.total} songs copied to `"),
    "panel_miss": ("content/spotify.ts", "`${res.notFound.length} not found on TIDAL`"),
    "copy_missing": ("content/spotify.ts", "'Copy missing list'"),
    "close": ("content/spotify.ts", "'Close'"),
    "settings_login": ("popup/index.html", "Settings &amp; login"),
    "opt_1": ("options/index.html", "1 · Music service"),
    "opt_2": ("options/index.html", "2 · App credentials"),
    "opt_3": ("options/index.html", "3 · Register this redirect URI (required)"),
    "opt_4": ("options/index.html", "4 · Connect"),
    "save_client": ("options/index.html", "Save client ID"),
    "copied_check": ("options/options.ts", "'Copied ✓'"),
    "saved_check": ("options/options.ts", "'Saved ✓'"),
    "login_to": ("options/options.ts", "`Log in to ${meta.label}`"),
    "connected": ("options/options.ts", "`Connected to ${label}`"),
    "not_connected": ("options/options.ts", "`Not connected to ${label}`"),
}


def ui_check() -> None:
    for key, (rel, s) in UI.items():
        need(s in code(rel), f"the label {key} ({s}) in src/{rel}")


def ui_colours() -> dict[str, str]:
    """The pill and toast colours from src/content/ui.ts."""
    src = code("content/ui.ts")
    return {
        "pill": one(r"\.tp-add-btn \{.*?background: ([^;]+);", src, "the pill colour", re.S).group(1),
        "done": one(r"\.tp-add-btn\.tp-done \{ background: (#[0-9a-f]+)", src, "the done colour").group(1),
        "dupe": one(r"\.tp-add-btn\.tp-dupe \{ background: (#[0-9a-f]+)", src, "the already colour").group(1),
        "ok": one(r"\.tp-toast\.tp-ok\s+\{ background: (#[0-9a-f]+)", src, "the toast colour").group(1),
        "info": one(r"\.tp-toast\.tp-info \{ background: (#[0-9a-f]+)", src, "the info toast colour").group(1),
    }


def icon_png() -> bytes:
    p = ROOT / "src/assets/metal-hand.png"
    need(p.exists(), "src/assets/metal-hand.png")
    return p.read_bytes()


def icon_credit() -> tuple[str, str]:
    m = one(r"\*\*Metal Hand\*\* icon by \*\*(.+?)\*\* from the \[Noun Project\]\((.+?)\)", credits(), "the icon credit")
    return m.group(1), m.group(2)


def sponsor_links() -> list[tuple[str, str]]:
    return re.findall(r"\[([^\]]+)\]\((https://[^)]+)\)", support())


def has_license() -> bool:
    return any((ROOT / n).exists() for n in ("LICENSE", "LICENSE.md", "LICENSE.txt"))
