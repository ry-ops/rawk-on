<p align="center">
  <img src="docs/hero.svg" width="100%" alt="Hover a song card on The Current, click the horns Add button; Rawk On matches the right track on title plus artist plus album, files it in a daily playlist, de-duped — or grabs a whole hour at once.">
</p>

<h1 align="center">🤘 Rawk On</h1>

<p align="center"><b>The Current's on-air playlist → a daily TIDAL or Spotify playlist.</b> A Chrome (Manifest V3) extension: add one track at a time, bulk-capture a whole hour block, or copy a Spotify playlist to TIDAL and keep it in sync.</p>

<p align="center"><a href="https://chromewebstore.google.com/detail/rawk-on/kipndgkabimjekfjoaomhgnkfcbcbmeb"><b>Add to Chrome</b></a> · the Chrome Web Store has version 1.1.2, which adds songs from The Current. For <b>Copy to TIDAL</b> and <b>Sync</b>, <a href="#build--load">build and load 1.3.0</a> until the store catches up.</p>

<p align="center"><a href="https://ry-ops.github.io/rawk-on/"><b>ry-ops.github.io/rawk-on</b></a> · animated tutorials for every feature, step-by-step setup, and the song matcher to try in your browser</p>

<p align="center">
  <img src="https://img.shields.io/badge/Chrome-MV3%20extension-4285F4?logo=googlechrome&logoColor=white" alt="Chrome MV3">
  <img src="https://img.shields.io/badge/TIDAL-%E2%9C%93-000000?logo=tidal&logoColor=white" alt="TIDAL">
  <img src="https://img.shields.io/badge/Spotify-%E2%9C%93-1ED760?logo=spotify&logoColor=white" alt="Spotify">
  <img src="https://img.shields.io/badge/auth-PKCE%20(no%20secret)-ff2d55" alt="PKCE">
  <img src="https://img.shields.io/badge/TypeScript-Vite%20%C2%B7%20CRXJS-3178c6?logo=typescript&logoColor=white" alt="TypeScript">
</p>

---

## What it does

- **Add a track** — hover a card on [The Current](https://www.thecurrent.org/playlist/the-current), click 🤘 **Add**. It searches your chosen service, matches on **title + artist + album**, and files the song in a daily playlist (`The Current - YYYY-MM-DD`), de-duped.
- **Add an hour** — click **Add hour** on a block (e.g. `9 AM–10 AM`) to bulk-add every song to its own playlist.
- **The right song, not just the popular one** — candidates are scored; if nothing matches the title, it adds **nothing** rather than the wrong track.
- **Your choice of service** — switch between TIDAL and Spotify anytime. Each keeps its own login and its own daily playlists, so you can bounce back and forth with no re-login and nothing to reset.
- **Copy a Spotify playlist to TIDAL** — open any playlist on [open.spotify.com](https://open.spotify.com) and click 🤘 **Copy to TIDAL**. It reads the songs off the page, matches each one on TIDAL, and builds a new TIDAL playlist with the same name, in the same order. No Spotify developer app or Spotify login needed.
- **Keep it in sync** — open the same Spotify playlist later and the button reads **Sync to TIDAL**. It adds only the songs that are new since last time to the end of the same TIDAL playlist. It never removes anything, and a song you took off the TIDAL playlist stays off.
- **Resilient** — backs off and retries on rate limits (HTTP 429), and handles The Current's full stream family (Radio Heartland, Purple Current, Carbon Sound, …), each scoped to its own daily playlist.

## How it's built

<p align="center">
  <img src="docs/architecture.svg" width="100%" alt="A content script on thecurrent.org extracts song cards and shows Add buttons, messages the MV3 service worker, which routes to the active provider — TIDAL (JSON:API) or Spotify (REST) — each doing PKCE auth, search and playlist writes; shared/match.ts scores candidates and chrome.storage.local holds per-provider tokens and the daily-playlist cache.">
</p>

One `MusicProvider` interface, two backends. The content script extracts song cards and renders the Add pills; the MV3 service worker routes messages to whichever provider is active; `shared/match.ts` does the title+artist+album scoring; `chrome.storage.local` keeps per-provider tokens, the daily-playlist cache, and which TIDAL playlist each copied Spotify playlist went to. A second content script on `open.spotify.com` reads playlist pages for **Copy to TIDAL** and talks to the worker over a port, so progress can stream back while a long playlist is matched.

> **Privacy:** auth is Authorization Code + **PKCE** (the public-client flow) for both services. The only credential is the **client ID**, which is public by design — no secret ships in the bundle. Client IDs are entered at runtime; OAuth tokens live in `chrome.storage.local` (same risk profile as a logged-in session cookie).

## Prerequisites

- Node 20+ and npm.
- A **paid subscription** for whichever service you use:
  - **TIDAL** — any paid plan (TIDAL discontinued its free tier in April 2024, so all active accounts are paid).
  - **Spotify** — **Premium** is required; the Web API blocks playlist writes for non-Premium accounts.
- A developer app for each service: [developer.tidal.com](https://developer.tidal.com) · [developer.spotify.com](https://developer.spotify.com/dashboard).

## Build & load

No build needed for version 1.1.2: [Add to Chrome](https://chromewebstore.google.com/detail/rawk-on/kipndgkabimjekfjoaomhgnkfcbcbmeb). To get Copy to TIDAL and Sync, build 1.3.0 yourself:

```bash
npm install
npm run build        # type-checks, then emits dist/
```

1. Go to `chrome://extensions`, enable **Developer mode**.
2. **Load unpacked** → select the `dist/` folder.

(`npm run dev` runs an HMR dev server for iterating.)

Watch it first: the [install walkthrough](https://ry-ops.github.io/rawk-on/#install) animates each step, from `npm install` to the card in `chrome://extensions`.

## Connect your music service (one-time)

1. Click the extension icon → **Settings & login**.
2. Choose **TIDAL** or **Spotify** using the tab at the top.
3. **Copy the Redirect URI** shown (e.g. `https://<extension-id>.chromiumapp.org/`).
4. In the developer portal, open your app, add that exact URI to its **Redirect URIs**, and **Save**. (Login fails until you do.)
5. Back in Settings, enter your **Client ID**, **Save**, then **Log in**.

Step-by-step guides: **[Connect Spotify](docs/setup-spotify.md)** · **[Connect TIDAL](docs/setup-tidal.md)** · **[animated walkthrough](https://ry-ops.github.io/rawk-on/#connect)**.

> Log in with your **listening** account — it's the one whose playlists get created. A pinned `key` in `manifest.config.ts` keeps the extension ID (and redirect URI) constant across reloads and machines.

**Spotify gotcha:** a new app starts in development mode, which surfaces as a confusing `403` on playlist writes (reads still work). The app owner needs Premium, **and** your listening account must be allowlisted under **User Management**. Full details in [Connect Spotify](docs/setup-spotify.md).

## Use it

Open <https://www.thecurrent.org/playlist/the-current>:

- Hover a card → 🤘 **Add** (the toast shows the matched title + time).
- Click **Add hour** in any hour header → the whole hour lands in its own playlist.

Animated tutorials, one step at a time: [add a song](https://ry-ops.github.io/rawk-on/#add) · [add an hour](https://ry-ops.github.io/rawk-on/#hour) · [copy a playlist](https://ry-ops.github.io/rawk-on/#copy) · [sync it](https://ry-ops.github.io/rawk-on/#sync).

### Copy a Spotify playlist to TIDAL

1. Connect **TIDAL** once (Settings → **TIDAL** tab → **Log in**). You can switch the active service back to Spotify afterwards; the TIDAL login stays, and Copy to TIDAL always writes to TIDAL.
2. Open a playlist on [open.spotify.com](https://open.spotify.com), e.g. `https://open.spotify.com/playlist/…`.
3. Click 🤘 **Copy to TIDAL** next to the Play button (it floats top-right if Spotify moves that bar).

What happens:

- **Reading** — Spotify's web player only keeps the rows near your screen on the page, so Rawk On scrolls the list from the top and collects every row, checking against the playlist's own song count. It scrolls back to the top when it's done.
- **Matching** — each song goes through the same title + artist + album scoring as the Add buttons, plus the track's **length** as a tie-breaker. Spotify's ` - Remastered 2011` style suffixes are dropped before searching. If nothing matches a title, that song is left out rather than swapped for the wrong one.
- **Writing** — the first time, a new, unlisted TIDAL playlist named after the Spotify one, songs in the same order. If nothing matches at all, no playlist is created.
- **The misses** — a card lists every song that didn't match (numbered by its spot in the Spotify playlist), with a **Copy missing list** button. Podcast episodes and local files are skipped and counted.

### Sync it later

Once a Spotify playlist has been copied, its button reads 🤘 **Sync to TIDAL**. Click it any time the Spotify playlist changes:

- New songs are added to the **end** of the same TIDAL playlist, in Spotify order, each once. The card says how many were added and how many were already there.
- Nothing is ever removed from TIDAL. Songs you added there by hand stay, and a song you **removed** on TIDAL stays removed.
- Songs matched last time aren't searched again; only new songs and last time's misses are. A song that has since shown up on TIDAL gets added.
- If you deleted the TIDAL playlist, the next click makes a fresh copy (that's also how to start over). The link lives in this browser only, so another browser or computer starts with a new copy.

Details in [ADR 0003](docs/adr/0003-sync-copied-playlists.md).

**Maintenance:** Settings → **Clear cached playlists** (per service, two-click confirm) for when you've deleted a daily playlist on the service and want a fresh one. Your login isn't affected.

## Debugging

Flip `DEBUG = true` in `src/shared/config.ts` to log every request in the service-worker console.

- `await rawkSearch('artist title')` — in the **service-worker** console, prints ranked results for the active provider.
- `__tidalPoolSelfTest()` — in the **page** console, checks the DOM selectors.
- `__rawkSpotifySelfTest()` — on a Spotify playlist page, prints the playlist name, the expected song count and the rows it can read right now, without scrolling or touching TIDAL.

Both page helpers live in the extension's isolated world: in DevTools, pick **Rawk On** in the console's context dropdown (it says `top` by default) before calling them.

If the page DOM changes and buttons stop appearing, the selectors live in one place per site: [`src/content/selectors.ts`](src/content/selectors.ts) (The Current) and [`src/content/spotify-selectors.ts`](src/content/spotify-selectors.ts) (Spotify).

## Chrome Web Store

Rawk On is in the [Chrome Web Store](https://chromewebstore.google.com/detail/rawk-on/kipndgkabimjekfjoaomhgnkfcbcbmeb). The store has version **1.1.2**, which adds a track or a whole hour from The Current. Copy to TIDAL and Sync came in 1.2.0 and 1.3.0, so until the store has 1.3.0, [build and load it yourself](#build--load) to get them. Use one copy or the other, not both, or The Current's cards show two Add buttons. Either way, copy the redirect URI from Rawk On's Settings: the store copy and one you load yourself have different extension IDs, so their redirect URIs differ.

Publishing notes: [docs/PUBLISHING.md](docs/PUBLISHING.md) and [docs/cws-listing.md](docs/cws-listing.md). The privacy policy is hosted at <https://ry-ops.github.io/rawk-on/privacy/>, rebuilt from the manifest and code on every change ([`public/privacy.html`](public/privacy.html) is the copy that ships with the extension).

## Roadmap

Rawk On runs in Chrome today. Edge, Firefox and Safari are next, in that order: see [ROADMAP.md](ROADMAP.md).

## Support

Rawk On is something I build and maintain on my own. If it's useful to you, you can sponsor it on [GitHub Sponsors](https://github.com/sponsors/ry-ops) or [buy me a coffee on Ko-fi](https://ko-fi.com/ryops). Stars and bug reports help too.

## Credits

**Metal Hand** icon by **Berkah Icon** from the [Noun Project](https://thenounproject.com/icon/metal-hand-1200426/) (#1200426, CC BY). The same attribution appears in the Chrome Web Store listing.

## Changelog

**v1.3.0** — **Sync to TIDAL**: Copy to TIDAL remembers which TIDAL playlist each Spotify playlist went to. Running it again on the same playlist adds only new songs to the end of that TIDAL playlist, skips songs you removed on TIDAL, and reuses earlier matches so only new or missed songs are searched. If the TIDAL playlist was deleted, it makes a fresh copy. See [ADR 0003](docs/adr/0003-sync-copied-playlists.md).

**v1.2.0** — **Copy to TIDAL** on Spotify playlist pages: reads the playlist from the page (no Spotify developer app or login), matches each song on TIDAL with title + artist + album + length, and creates a new TIDAL playlist in the same order, listing any misses. Track length is now a tie-breaker in matching for sources that show it. See [ADR 0002](docs/adr/0002-read-spotify-playlists-from-the-page.md).

**v1.1.2** — Fixed TIDAL search (migrated to `GET /searchSuggestions?filter[query]=…&include=directHits` after TIDAL retired the old path-parameter endpoint); fixed stream misdetection on The Current's Next.js client-side routing (active stream re-detected from the live URL on every add); add-track failures now log full details to the page console.

**v1.1.0–1.1.1** — Multi-stream support across The Current's stream family + Carbon Sound; tab-based TIDAL login to get past DataDome bot protection (intercepts the OAuth redirect via `webNavigation`).

**v1.0.x** — Initial TIDAL + Spotify support, paid-subscription docs, base single-stream capture.

<!-- org-footer -->
---

<p align="center"><sub>Part of <a href="https://github.com/ry-ops">ry-ops</a> · building the pipes between infrastructure, automation, and observability · built by <a href="https://github.com/ry-ops">ry-ops</a></sub></p>
