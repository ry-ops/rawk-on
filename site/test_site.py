"""Checks for Rawk On's GitHub Pages site: python3 -m unittest discover -s site -p "test_*.py"

Standard library only (node, when it's installed, also runs demo.js against the Python matcher).
Builds the site twice and fails when the site and the repository disagree (README, setup guides,
ROADMAP.md, the manifest's permissions and hosts, the stations, the scoring weights in match.ts),
when the copy slips into the plural, when a link or anchor goes nowhere, when the page loads
anything from another origin, when a picture's resting frame isn't its last, or when the two
builds differ.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import build as B  # noqa: E402
import source as S  # noqa: E402



class Page(HTMLParser):
    """Collects what the tests look at: ids, links, scripts, metas, headings and visible text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.scripts: list[dict] = []
        self.meta: dict[str, str] = {}
        self.h1 = 0
        self.svgs: list[dict] = []
        self.text: list[str] = []
        self._skip = 0
        self._script: dict | None = None
        self._template = 0
        self.lang = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "template":
            self._template += 1
        if self._template:
            return
        if tag == "html":
            self.lang = a.get("lang", "")
        if "id" in a:
            self.ids.append(a["id"])
        for k in ("href", "src"):
            if k in a and tag not in ("use",):
                self.links.append((tag, a[k]))
        if tag == "meta":
            key = a.get("name") or a.get("property") or a.get("http-equiv")
            if key and key not in self.meta:
                self.meta[key] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.meta["canonical"] = a["href"]
        if tag == "h1":
            self.h1 += 1
        if tag == "svg":
            self.svgs.append(a)
        if tag == "script":
            self._script = {**a, "body": ""}
        if tag in ("script", "style", "svg"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "template":
            self._template -= 1
            return
        if self._template:
            return
        if tag == "script" and self._script is not None:
            self.scripts.append(self._script)
            self._script = None
        if tag in ("script", "style", "svg"):
            self._skip -= 1

    def handle_data(self, data):
        if self._script is not None:
            self._script["body"] += data
        elif not self._skip and not self._template:
            self.text.append(data)

    @property
    def visible(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.text))


def parse(path: Path) -> Page:
    p = Page()
    p.feed(path.read_text())
    return p


def graph(page: Page) -> list[dict]:
    blobs = [json.loads(s["body"]) for s in page.scripts if s.get("type") == "application/ld+json"]
    assert len(blobs) == 1, "one JSON-LD block per page"
    return blobs[0]["@graph"]


PAGES = ["index.html", "privacy/index.html", "404.html"]


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "a"
        B.build(cls.out)
        cls.pages = {name: parse(cls.out / name) for name in PAGES}
        cls.index = cls.pages["index.html"]
        cls.html = (cls.out / "index.html").read_text()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    # --- the files ---------------------------------------------------------------------------

    def test_files(self):
        for name in PAGES + ["llms.txt", "llms-full.txt", "rawk-on.json", "feed.xml", "sitemap.xml", "robots.txt",
                             "site.webmanifest", "favicon.svg", ".nojekyll", "site.js", "demo.js", "og.png",
                             "ry-ops.png", "horns.png"]:  # fmt: skip
            self.assertTrue((self.out / name).exists(), name)
        self.assertTrue(any((self.out / "fonts").glob("*.woff2")))

    def test_build_is_reproducible(self):
        other = Path(self.tmp.name) / "b"
        B.build(other)
        for p in self.out.rglob("*"):
            if p.is_file():
                self.assertEqual(p.read_bytes(), (other / p.relative_to(self.out)).read_bytes(), p.name)

    def test_meta(self):
        for name, page in self.pages.items():
            self.assertEqual(page.lang, "en")
            self.assertEqual(page.h1, 1, f"{name} has one h1")
            for key in ("description", "og:title", "og:image", "twitter:card", "Content-Security-Policy", "viewport"):
                self.assertIn(key, page.meta, f"{name}: {key}")
            self.assertLessEqual(len(page.meta["description"]), 160, name)
        self.assertEqual(self.index.meta["canonical"], B.SITE)
        self.assertEqual(self.pages["privacy/index.html"].meta["canonical"], B.PRIVACY)
        self.assertIn("noindex", self.pages["404.html"].meta["robots"])

    def test_crawler_files(self):
        sm = ET.fromstring((self.out / "sitemap.xml").read_text())
        locs = [e.text for e in sm.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(locs, [B.SITE, B.PRIVACY])
        self.assertIn("Sitemap: " + B.SITE + "sitemap.xml", (self.out / "robots.txt").read_text())
        feed = ET.fromstring((self.out / "feed.xml").read_text())
        entries = feed.findall("{http://www.w3.org/2005/Atom}entry")
        self.assertEqual(len(entries), len(S.changelog()))
        data = json.loads((self.out / "rawk-on.json").read_text())
        self.assertEqual(data["version"], S.version())
        self.assertEqual(len(data["stations"]), len(S.streams()))
        self.assertEqual(data["chrome_web_store"], {"url": S.store_url(), "version": S.store_version()})
        llms = (self.out / "llms.txt").read_text()
        self.assertIn(B.PRIVACY, llms)
        self.assertIn(S.store_url(), llms)

    def test_social_card(self):
        size = struct.unpack(">II", (HERE / "og.png").read_bytes()[16:24])
        self.assertEqual(size, (1200, 630))
        stamp = json.loads((HERE / "og.json").read_text())
        self.assertEqual(stamp, json.loads(json.dumps(B.og_stamp())), "og.png is stale: run python3 site/build.py --og")

    def test_share_and_stars(self):
        self.assertIn(f'data-stars="{B.SLUG}"', self.html)
        for net in ("x.com/intent", "linkedin.com/sharing", "bsky.app/intent", "news.ycombinator.com", "reddit.com/submit"):
            self.assertIn(net, self.html)
        self.assertIn('class="copylink"', self.html)

    def test_structured_data(self):
        g = graph(self.index)
        types = {n["@type"] for n in g}
        for t in ("WebSite", "Organization", "WebPage", "SoftwareApplication", "SoftwareSourceCode", "ItemList", "FAQPage", "HowTo"):
            self.assertIn(t, types)
        app = next(n for n in g if n["@type"] == "SoftwareApplication")
        self.assertEqual(app["softwareVersion"], S.version())
        faq = next(n for n in g if n["@type"] == "FAQPage")
        self.assertEqual(len(faq["mainEntity"]), len(B.FAQ))
        for how in (n for n in g if n["@type"] == "HowTo"):
            self.assertTrue(how["step"], how["name"])
        for name in ("privacy/index.html", "404.html"):
            graph(self.pages[name])

    def test_structured_data_is_visible(self):
        """Every FAQ answer and HowTo step in the JSON-LD is also on the page, for people."""
        text = self.index.visible
        g = graph(self.index)
        for q in next(n for n in g if n["@type"] == "FAQPage")["mainEntity"]:
            self.assertIn(q["name"], text)
            self.assertIn(q["acceptedAnswer"]["text"][:60], text)
        for how in (n for n in g if n["@type"] == "HowTo"):
            for step in how["step"]:
                self.assertIn(step["text"], text, how["name"])

    # --- the site matches the repository -----------------------------------------------------

    def test_faq_answers_are_the_docs(self):
        corpus = S.corpus()
        for q, a in B.FAQ:
            self.assertIn(a, corpus, f"FAQ answer to {q!r} isn't word for word in the README or setup guides")

    def test_every_readme_section_is_a_question(self):
        self.assertEqual(set(S.sections()[1]), set(B.QUESTIONS))
        for aid, q in B.QUESTIONS.values():
            self.assertIn(f'id="{aid}"', self.html)
            self.assertIn(escape(q, quote=True), self.html)

    def test_unmapped_section_fails_the_build(self):
        saved = B.QUESTIONS.pop("Credits")
        try:
            with self.assertRaises(SystemExit):
                B.build(Path(self.tmp.name) / "c")
        finally:
            B.QUESTIONS["Credits"] = saved

    def test_counts_match_the_source(self):
        text = self.index.visible
        self.assertIn(S.version(), text)
        for _, label in S.streams():
            self.assertIn(label, text)
        self.assertIn(S.daily_name(art.STATION, "YYYY-MM-DD"), text)
        for row in S.roadmap():
            self.assertIn(B.plain(row[0]), text)

    def test_matcher_weights_come_from_match_ts(self):
        ts = (B.ROOT / "src/shared/match.ts").read_text()
        for k in ("title", "artist", "album", "duration"):
            self.assertTrue(B.W[k] > 0)
        for k, n in (("title", "100"), ("artist", "10"), ("duration", "0.4"), ("rank", "0.001")):
            self.assertIn(f"* {n}", ts, k)
            self.assertEqual(f"{B.W[k]:g}", n, k)
        demo = (self.out / "demo.js").read_text()
        for n in ("100", "0.4", "0.001", "3000", "10000"):
            self.assertNotRegex(demo, rf"(?<![\w.]){re.escape(n)}(?![\w.])", f"demo.js hard-codes {n}; it reads the weights from the page")
        m = re.search(r'data-matcher="([^"]+)"', self.html)
        self.assertEqual(json.loads(unescape(m.group(1)))["w"], B.W)

    def test_matcher_examples(self):
        """Each example shows what it says it shows."""
        picks = []
        for p in B.PRESETS:
            rows, best = B.score(p["want"], p["cands"])
            picks.append(best)
        self.assertEqual(picks, [3, 2, None])
        self.assertIn("within 3 seconds", B.explain(B.PRESETS[0]["cands"], *B.score(B.PRESETS[0]["want"], B.PRESETS[0]["cands"])))
        self.assertIn("artist matches", B.explain(B.PRESETS[1]["cands"], *B.score(B.PRESETS[1]["want"], B.PRESETS[1]["cands"])))
        self.assertTrue(B.explain(B.PRESETS[2]["cands"], *B.score(B.PRESETS[2]["want"], B.PRESETS[2]["cands"])).startswith("Nothing"))
        self.assertEqual(B.norm("Café Tacvba & Friends (Live) feat. X"), "cafe tacvba and friends")

    @unittest.skipUnless(shutil.which("node"), "node isn't installed")
    def test_demo_js_agrees_with_python(self):
        """demo.js and the Python port give the same scores and verdicts, on the examples and on edits."""
        cases = []
        for p in B.PRESETS:
            for want in (p["want"], {**p["want"], "album": ""}, {**p["want"], "length": ""},
                         {**p["want"], "title": p["want"]["title"] + " (Live)"}, {**p["want"], "artist": "Someone Else"}):
                rows, best = B.score(want, p["cands"])
                cases.append({"want": want, "cands": p["cands"],
                              "totals": [f"{r['total']:.3f}" for r in rows], "verdict": B.explain(p["cands"], rows, best)})
        js = (HERE / "demo.js").read_text()
        harness = """
const cases = %s, W = %s;
let box = null, out = [];
const fakeEl = () => ({ textContent: "", className: "", append() {}, replaceChildren(...rows) { this.rows = rows; },
  setAttribute() {}, addEventListener() {}, classList: { toggle() {} } });
const tbody = fakeEl(), verdict = fakeEl();
globalThis.document = {
  querySelector: s => s === "[data-matcher]" ? box : null,
  createElement: tag => { const e = fakeEl(); e.tag = tag; e.kids = []; e.append = (...k) => e.kids.push(...k); return e; },
};
for (const c of cases) {
  const inputs = Object.entries(c.want).map(([name, value]) => ({ name, value, addEventListener() {} }));
  box = { dataset: { matcher: JSON.stringify({ w: W, presets: [{ want: c.want, cands: c.cands }] }) },
          querySelector: s => s === "tbody" ? tbody : verdict,
          querySelectorAll: s => s.includes("input") ? inputs : [], classList: { toggle() {} } };
  eval(%s);
  out.push({ totals: tbody.rows.map(r => r.kids[2].textContent), verdict: verdict.textContent });
}
console.log(JSON.stringify(out));
""" % (json.dumps(cases), json.dumps(B.W), json.dumps(js))
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(harness)
        res = subprocess.run(["node", f.name], capture_output=True, text=True, check=True)
        got = json.loads(res.stdout)
        for c, g in zip(cases, got):
            self.assertEqual(g["totals"], c["totals"], c["want"])
            self.assertEqual(g["verdict"], c["verdict"], c["want"])

    def test_tutorial_steps(self):
        for name, (dur, steps) in art.STEPS.items():
            ts = [t for t, _ in steps]
            self.assertEqual(ts, sorted(ts), name)
            self.assertTrue(0 <= ts[0] and ts[-1] < 1, name)
            self.assertIn(f'data-steps="{name}" data-dur="{dur:g}"', self.html)
            self.assertIn(f'data-for="fig-{name}"', self.html)
            for _, text in steps:
                self.assertIn(escape(text, quote=False), self.html)

    def test_privacy_page_covers_the_manifest(self):
        page = self.pages["privacy/index.html"].visible
        for p in S.manifest_list("permissions"):
            self.assertIn(p, page, f"privacy page leaves out the {p} permission")
        for h in B.privacy_hosts():
            self.assertIn(h, page)
        for k in S.storage_keys():
            self.assertIn(k, page)
        self.assertIn("webNavigation", page)

    # --- who it's from and how it reads ------------------------------------------------------

    def test_says_who_made_it(self):
        for name, page in self.pages.items():
            text = page.visible
            self.assertIn("Hi, I'm Ryan, and ry-ops is the name I make things under", text, name)
            self.assertIn("isn't made, endorsed or affiliated", text, name)
            self.assertIn("ry-ops.dev", self.html)

    def test_store_link_and_version(self):
        """The store link and version come from the README, and the page says which features the store copy lacks."""
        url, store_v = S.store_url(), S.store_version()
        self.assertTrue(url.startswith("https://chromewebstore.google.com/detail/rawk-on/"))
        self.assertGreaterEqual(self.html.count(f'href="{url}">Add to Chrome</a>'), 3, "hero, install and store bands")
        text = self.index.visible
        self.assertIn(f"Version {store_v} is in the Chrome Web Store", text)
        self.assertNotIn("isn't in the Chrome Web Store yet", text)
        if store_v != S.version():
            self.assertIn(f"until the store has {S.version()}", text)
            self.assertIn("Copy to TIDAL and Sync", text)
        app = next(n for n in graph(self.index) if n.get("@type") == "SoftwareApplication" and n.get("installUrl"))
        self.assertEqual(app["installUrl"], url)

    def test_no_brand_art(self):
        """The Current, TIDAL and Spotify are named in text only; no logo files or brand images."""
        for p in self.out.rglob("*"):
            self.assertNotRegex(p.name.lower(), r"tidal|spotify|current|mpr")
        for tag, href in self.index.links:
            if tag == "img":
                self.assertNotRegex(href.lower(), r"tidal|spotify|thecurrent")

    def test_copy_says_i(self):
        for name, page in self.pages.items():
            hits = re.findall(r"\b(we|We|our|Our|us|We're|we're|we've)\b", page.visible)
            self.assertFalse(hits, f"{name}: ry-ops copy is first person singular, not plural: {hits}")
        self.assertIn("I wrote", self.index.visible)

    def test_no_secrets_or_placeholders(self):
        for p in self.out.rglob("*"):
            if p.suffix in (".html", ".txt", ".json", ".xml", ".js"):
                t = p.read_text()
                for bad in ("TODO", "FIXME", "lorem", "Lorem", "XXX", "undefined</", ">undefined", "None</", ">None<", "ghp_", "github_pat_"):
                    self.assertNotIn(bad, t, f"{p.name} contains {bad}")

    def test_no_raw_markdown(self):
        for name, page in self.pages.items():
            text = page.visible
            for bad in ("**", "](", "<img", "<br"):
                self.assertNotIn(bad, text, f"{name} shows raw Markdown {bad!r}")

    def test_readme_links_the_site(self):
        readme = S.readme()
        self.assertIn(B.SITE, readme)
        self.assertIn(B.PRIVACY, readme)

    # --- links, ids and code -----------------------------------------------------------------

    def test_links_resolve(self):
        for name, page in self.pages.items():
            here = (self.out / name).parent
            for tag, href in page.links:
                if href.startswith(("mailto:", "data:")) or (href.startswith("http") and not href.startswith(B.SITE)):
                    continue
                url = urlsplit(href)
                if href.startswith(B.SITE):
                    target = self.out / url.path[len("/rawk-on/"):]
                elif url.path:
                    target = (here / url.path).resolve()
                else:
                    target = self.out / name
                if target.is_dir() or str(target).endswith("/"):
                    target = target / "index.html"
                self.assertTrue(target.exists(), f"{name}: {href} goes nowhere")
                if url.fragment:
                    self.assertIn(url.fragment, parse(target).ids if target.suffix == ".html" else [], f"{name}: #{url.fragment} missing")

    def test_repo_links_exist(self):
        for name in PAGES:
            for m in re.finditer(r'href="https://github\.com/ry-ops/rawk-on/(?:blob|tree)/main/([^"#?]+)', (self.out / name).read_text()):
                self.assertTrue((B.ROOT / unescape(m.group(1))).exists(), m.group(1))

    def test_ids_are_unique(self):
        for name, page in self.pages.items():
            dup = {i for i in page.ids if page.ids.count(i) > 1}
            self.assertFalse(dup, f"{name} repeats ids {dup}")

    def test_no_third_party_code(self):
        for name, page in self.pages.items():
            for tag, href in page.links:
                if tag in ("script", "img", "iframe", "source", "video", "audio"):
                    self.assertFalse(href.startswith("http") and not href.startswith(B.SITE), f"{name} loads {href}")
            self.assertNotIn("<iframe", (self.out / name).read_text())
        js = (self.out / "site.js").read_text()
        self.assertEqual(set(re.findall(r"https://[\w.-]+", js)), {"https://api.github.com"})
        demo = (self.out / "demo.js").read_text()
        self.assertFalse(re.findall(r"https?://", demo), "the matcher talks to nothing")
        for call in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "localStorage", "innerHTML"):
            self.assertNotIn(call, demo, f"the matcher doesn't use {call}")

    def test_csp_allows_only_the_theme_script(self):
        digest = base64.b64encode(hashlib.sha256(B.THEME_JS.encode()).digest()).decode()
        for name, page in self.pages.items():
            csp = page.meta["Content-Security-Policy"]
            self.assertIn(f"'sha256-{digest}'", csp)
            self.assertIn("connect-src https://api.github.com", csp)
            for rule in ("object-src 'none'", "frame-src 'none'", "form-action 'none'", "base-uri 'self'"):
                self.assertIn(rule, csp)
            inline = [s for s in page.scripts if "src" not in s and s.get("type") != "application/ld+json"]
            self.assertEqual([s["body"] for s in inline], [B.THEME_JS], f"{name} has one inline script")

    def test_page_weight(self):
        self.assertLess((self.out / "index.html").stat().st_size, 420_000)
        self.assertLess((self.out / "site.js").stat().st_size, 14_000)
        self.assertLess((self.out / "demo.js").stat().st_size, 8_000)
        self.assertLess((self.out / "og.png").stat().st_size, 300_000)

    def test_phone_margins(self):
        css = B.CSS.replace(" ", "")
        for rule in (".wrap{padding-inline:max(20px,env(safe-area-inset-left),env(safe-area-inset-right))}",
                     ".foot{padding-bottom:max(28px,env(safe-area-inset-bottom))}"):
            self.assertTrue(rule in css, rule)

    # --- art and motion ----------------------------------------------------------------------

    def test_svgs_are_labelled(self):
        for name, page in self.pages.items():
            for a in page.svgs:
                if a.get("aria-hidden") == "true" or a.get("x") is not None:
                    continue
                self.assertEqual(a.get("role"), "img", f"{name}: {a.get('class')}")
                self.assertTrue(a.get("aria-label") or a.get("aria-labelledby"), f"{name}: {a.get('class')}")

    def test_svgs_parse(self):
        for m in re.finditer(r"<svg\b.*?</svg>", self.html, re.S):
            ET.fromstring(m.group(0).replace("xlink:href", "href").replace("&nbsp;", "&#160;"))

    def test_motion_plays_once(self):
        anims = re.findall(r"<(?:animate|animateTransform|animateMotion|set)\b[^>]*>", self.html)
        self.assertGreater(len(anims), 200)
        for a in anims:
            self.assertIn('begin="indefinite"', a)
            self.assertNotIn('repeatCount="indefinite"', a)
        self.assertNotIn("infinite", B.CSS, "CSS motion plays once")

    def test_resting_frame_is_the_last(self):
        """Without JavaScript (and in librsvg) a picture shows its base attributes, so each element
        animated by opacity rests where its animation ends (art.settle)."""
        for m in re.finditer(r'<(?!animate)\w+((?:\s[^<>]*?)?)(?<!/)><animate begin="indefinite" attributeName="opacity" values="([^"]*)"', self.html):
            last = m.group(2).split(";")[-1]
            op = re.search(r'\sopacity="([^"]*)"', m.group(1))
            self.assertIsNotNone(op, m.group(0)[:80])
            self.assertEqual(op.group(1), last, m.group(0)[:120])

    def test_scenes(self):
        wide = len(re.findall(r'<svg class="art (?:\w+ )?wide"', self.html))
        narrow = len(re.findall(r'<svg class="art (?:\w+ )?narrow"', self.html))
        self.assertEqual(wide, 10, "hero and nine scenes, each drawn for wide screens")
        self.assertEqual(narrow, wide, "and again for phones")

    def test_svg_transforms_measure_from_the_drawing(self):
        self.assertIn(".art g,.art path,.art rect,.art circle{transform-box:view-box}", B.CSS)
        self.assertGreater(B.CSS.rindex("transform-box:view-box"), B.CSS.rindex("transform-box:fill-box"))

    def test_palette_contrast(self):
        def lum(h):
            c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
            c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

        def ratio(a, b):
            la, lb = sorted((lum(a), lum(b)), reverse=True)
            return (la + 0.05) / (lb + 0.05)

        pal = {k: v for k, v in re.findall(r"(--[\w-]+):light-dark\((#[0-9a-f]{6},#[0-9a-f]{6})\)", B.CSS)}
        for fg in ("--ink", "--ink2", "--stone", "--accent-ink"):
            for bg in ("--bg", "--panel", "--desk", "--accent-wash"):
                for mode in (0, 1):
                    f, b = pal[fg].split(",")[mode], pal[bg].split(",")[mode]
                    self.assertGreaterEqual(ratio(f, b), 4.5, f"{fg} on {bg} ({'dark' if mode else 'light'})")


if __name__ == "__main__":
    unittest.main()
