# Chrome Web Store listing — copy & answers

Ready-to-paste content for the CWS Developer Dashboard. Listing:
<https://chromewebstore.google.com/detail/rawk-on/kipndgkabimjekfjoaomhgnkfcbcbmeb> (the store has
**1.1.2**; `main` is **1.3.0**). Upload package: **`rawk-on-v1.3.0.zip`** (repo root). Build it with **`npm run pack`** — that runs
the build and strips the manifest `key` (the store rejects uploads containing
`key`; we only pin it for a stable dev ID). Do **not** upload a plain
`npm run build` zip, or you'll get *"key field is not allowed in manifest."*

> ⚠️ **Redirect URI / extension ID:** the *published* extension ID is assigned by
> the store and differs from the dev ID (`cdimphoionaa…`). Users copy the live
> redirect URI from the extension's **Settings** page at runtime and paste it into
> their TIDAL/Spotify dev app — the setup docs already cover this. No listing change
> needed, just be aware the example URI in older docs is the dev one.

---

## Shipping 1.3.0 (from the store's 1.1.2)

What's new since 1.1.2: **Copy to TIDAL** (1.2.0) and **Sync to TIDAL** (1.3.0). Steps in the
dashboard:

1. Run `npm run pack` and upload `rawk-on-v1.3.0.zip` on the **Package** tab.
2. **Store listing tab:** paste the new detailed description below (it adds Copy to TIDAL and Sync).
   The summary below matches the manifest's new `description`. A screenshot of the Copy to TIDAL card would help but isn't required.
3. **Privacy tab:** the one new piece of site access is the `open.spotify.com` content script. Add
   its justification (the last row of the permission table below) and update the single purpose.
   `webNavigation` and the other hosts were already in 1.1.2.
4. **Privacy policy URL:** the listing points at `https://ry-ops.dev/privacy`, which doesn't yet
   mention `open.spotify.com`, Copy to TIDAL or `webNavigation`. Either update that page, or switch
   the URL to `https://ry-ops.github.io/rawk-on/privacy/`, which is rebuilt from the manifest and
   code on every change and already covers all three.
5. **Data usage:** 1.1.2 declares only "Authentication information". Copy to TIDAL reads song
   titles, artists, albums and lengths from the Spotify page and sends them to TIDAL's search, the
   same way the Add buttons already send The Current's song names. Decide whether that counts as
   "Website content" for the form.
6. Submit for review. Because 1.3.0 asks for access to a new site, Chrome turns the extension off
   for current users after it updates and asks each of them to approve the new access before it
   runs again.
7. When the store shows 1.3.0, change "The store has version **1.1.2**" in the README's Chrome Web
   Store section. The site and README stop telling people to build it themselves for the new
   features.

---

## Store listing tab

**Name**
```
Rawk On
```

**Summary** (short description, ≤132 chars; same as the manifest's `description`)
```
Add songs from The Current’s streams to a daily TIDAL or Spotify playlist, and copy Spotify playlists to TIDAL.
```

**Category**
```
Entertainment
```

**Language**
```
English (United States)
```

**Detailed description**

(written as one line per paragraph on purpose — hard-wrapping this text plus
its em dashes/curly quotes is what mangled it in chat; paste each paragraph
below as-is and let the CWS form do its own wrapping)

```
That song The Current just played? The one you meant to remember? Rawk On catches it before the next track buries it.

Rawk On adds a little to every stream in The Current's family - The Current, Radio Heartland, Local Current, Purple Current, The Siren, Teenage Kicks, Ritmofonica, Rock the Cradle, and more - plus sister station Carbon Sound. Hover any song on its playlist page and an "Add" pill appears - one click files it into a playlist on your own TIDAL or Spotify, stamped with today's date. Hear a whole hour worth keeping? Tap "Add hour" and the entire block lands at once, with anything you already saved quietly skipped.

Every stream gets its own playlist for every day, so a Tuesday afternoon on Radio Heartland never blurs into a Friday night on The Current. And because it names tracks by what actually landed - with a quick toast confirming the match - you're never guessing whether the right version made it in.

Run TIDAL today and Spotify tomorrow? Flip between them anytime. Each service keeps its own login and its own daily playlists, so there's no re-authenticating and nothing to reset when you switch.

Moving from Spotify to TIDAL? Open any playlist on Spotify's web player and click "Copy to TIDAL". Rawk On reads the songs off the page, matches each one on TIDAL, and builds a TIDAL playlist with the same name, in the same order, with a list of anything it couldn't find. No Spotify developer app or Spotify login needed for this. Add songs to the Spotify playlist later and the button reads "Sync to TIDAL": one click adds just the new songs to the end of the same TIDAL playlist, and never removes anything.

WHY YOU'LL KEEP IT
- Hover, click, saved - no copy-pasting song titles into a search box.
- Works across all of The Current's streams, plus Carbon Sound.
- Bank a whole hour in a single tap.
- TIDAL or Spotify, switchable on a whim.
- Copy a Spotify playlist to TIDAL, then keep it in sync with one click.
- A fresh, dated playlist for every stream you listen to.
- Duplicate-aware, with a toast that shows exactly what was added.

QUIETLY PRIVATE
No accounts. No servers. No analytics. No tracking. Your login stays in your browser and Rawk On only ever talks to the music service you connected - it uses OAuth (PKCE), so the only thing you paste in is a public client ID, never a password.
Full policy: https://ry-ops.github.io/rawk-on/privacy/

ONE-TIME SETUP
Rawk On runs on your own free developer credentials. Create a developer app on TIDAL or Spotify, paste the client ID into Settings, and you're set. Animated walkthroughs for both:
https://ry-ops.github.io/rawk-on/

Built by a listener, for listeners. Rawk on.

---
Icon: "Metal Hand" by Berkah Icon from the Noun Project.
```

> The description links the site's privacy page. If you keep `https://ry-ops.dev/privacy` as the
> listing's privacy URL instead, change the "Full policy" line to match, and add Copy to TIDAL,
> `open.spotify.com` and `webNavigation` to that page first (step 4 above).

---

## Privacy tab

**Single purpose**
```
Rawk On saves music into playlists on the user's own TIDAL or Spotify account: songs from
The Current's family of streams (and Carbon Sound) go into a daily, per-stream playlist, and a
Spotify playlist the user is viewing can be copied to, and kept in sync with, a TIDAL playlist.
```

**Permission justifications**

| Permission | Justification |
|---|---|
| `storage` | Persist the user's Client ID, OAuth tokens, and which service is active, locally in the browser. |
| `identity` | Open the TIDAL/Spotify OAuth login window via Chrome's identity API (PKCE). |
| `webNavigation` | Detect the redirect back from TIDAL's login page (opened in a normal tab so its bot-protection challenge can run) and capture the OAuth code, since `chrome.identity.launchWebAuthFlow`'s isolated popup can't clear that challenge. |
| `host: www.thecurrent.org` | Inject the "Add" / "Add hour" buttons onto whichever of The Current's stream playlist pages the user is viewing. |
| `host: www.carbonsound.fm` | Same, for Carbon Sound's playlist page (a sister MPR stream using the same template). |
| `host: openapi.tidal.com, auth.tidal.com, login.tidal.com` | Authenticate with TIDAL and add tracks to the user's playlists. |
| `host: api.spotify.com, accounts.spotify.com` | Authenticate with Spotify and add tracks to the user's playlists. |
| `content script: open.spotify.com` | Show a "Copy to TIDAL" button on Spotify playlist pages and, on click, read that playlist's titles/artists/albums/lengths from the page the user is viewing so they can be matched on TIDAL. No Spotify API or login is used. |

**Remote code:** No — all code is bundled in the package; nothing is loaded remotely.

**Data usage / privacy practices** (check these in the form)
- Does NOT collect or use data for: analytics, advertising, personalization, credit, sale.
- The only stored items (client ID, OAuth tokens, settings, a daily playlist-ID cache,
  and links from copied Spotify playlists to their TIDAL playlists)
  live in `chrome.storage.local` on the user's device and are never sent to the developer.
- Authentication and playlist data are exchanged **directly** with TIDAL/Spotify under
  their own privacy policies.
- Certify: not selling data, not using it for unrelated purposes, not for creditworthiness.

**Privacy policy URL**
```
https://ry-ops.github.io/rawk-on/privacy/
```
*(Rebuilt from the manifest and code on every change; `public/privacy.html` is the copy that ships
in the package. The live listing still uses `https://ry-ops.dev/privacy`: see step 4 above.)*

---

## Assets — all ready
- [x] **Repo public** — done (secret scan came back clean).
- [x] **Privacy policy live** at `https://ry-ops.github.io/rawk-on/privacy/`, covering every
      permission and host in the manifest (a site test checks that).
- [ ] **Package** — build `rawk-on-v1.3.0.zip` with `npm run pack` (no manifest `key`).
- [x] **Screenshots** — two 1280×800 24-bit PNGs (no alpha) in `docs/store/`
      (`screenshot-1`, `screenshot-2`).
- [x] **Store icon** — `docs/store/store-icon-128.png` (128×128).
- [x] **Small promo tile** — `docs/store/promo-small-440x280.png` (440×280, no alpha).
- [x] **Marquee promo tile** — `docs/store/promo-marquee-1400x560.png` (1400×560, no alpha).
