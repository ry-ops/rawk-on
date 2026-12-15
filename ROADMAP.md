# Rawk On roadmap: more browsers

I want Rawk On on Chrome, Microsoft Edge, Firefox and Safari. This is the plan
for getting there, in the order I'd do it.

## Where it stands today

| Browser | Status |
|---|---|
| **Chrome** | Shipping. Manifest V3, built with Vite + CRXJS into `dist/`, with a pinned `key` so the dev extension ID and OAuth redirect URI stay fixed. Store packaging is in `scripts/pack.mjs` and `docs/PUBLISHING.md`. |
| **Firefox** | **Not built yet.** There's no Firefox manifest, build target or `browser_specific_settings` in this repo (or on its other branches). If a Firefox build exists somewhere else, it should come into this repo so all browsers share one codebase. |
| **Microsoft Edge** | Not published. The Chrome build should load as is (Edge is Chromium), but I haven't tested it. |
| **Safari** | Not started. `docs/PUBLISHING.md` Phase 3 has the first notes. |

Copy to TIDAL (v1.2.0, the Spotify playlist copier) and Sync to TIDAL (v1.3.0) are plain content script + port + `fetch` code, so they should come along to every browser below with no changes beyond the build. The Spotify page selectors are the same in every browser. Sync links live in each browser's own `chrome.storage.local`, so a playlist copied in Chrome will be copied fresh the first time from Edge, Firefox or Safari (see ADR 0003).

## Shared groundwork (do once, before any new browser)

- [ ] **One build per browser.** Make `manifest.config.ts` take a target (`chrome`, `edge`, `firefox`, `safari`) and emit `dist/<target>/`. Keep the source shared; only the manifest and packaging differ.
- [ ] **`npm run build:<target>` and `npm run pack:<target>`**, with `pack.mjs` stripping `key` for every store build (all four stores assign their own IDs).
- [ ] **API namespace.** The code calls `chrome.*` with promises. Chrome, Edge, Firefox (MV3) and Safari all accept the `chrome` namespace, so I'll keep it and only add a small shim if a browser turns out to be missing a promise-based call.
- [ ] **Redirect URI per browser.** Each browser gives a different OAuth redirect URI, and each published ID differs from the dev ID. Settings already shows the live value to copy into the TIDAL / Spotify developer app; the setup docs should say "copy it from Settings" for every browser, not show a Chrome example.
- [ ] **Smoke test checklist** per browser: log in to TIDAL, Add a song on The Current, Add hour, Copy to TIDAL on a Spotify playlist, run it again to check it says Sync and adds nothing, log in to Spotify (write provider).

## 1. Microsoft Edge (smallest step)

Edge runs Chromium MV3 extensions, including `chrome.identity`, `webNavigation` and service workers.

- [ ] Load `dist/` unpacked in Edge and run the smoke test.
- [ ] Check `chrome.identity.getRedirectURL()` on Edge. It should still be a `https://<id>.chromiumapp.org/` address; TIDAL's tab-based login (which intercepts that redirect with `webNavigation`) should work unchanged.
- [ ] Register on the Microsoft Partner Center (free) and submit to **Edge Add-ons**: same zip as the Chrome Web Store, plus Edge's own listing, privacy policy link and screenshots.
- [ ] Note the published Edge ID and its redirect URI in the setup docs.

Expected effort: an evening, mostly the store listing.

## 2. Firefox

Firefox supports MV3 but differs from Chrome in a few places that matter here:

- [ ] **Background:** Firefox MV3 doesn't run `background.service_worker`; it uses an event page (`background.scripts`). The worker code has no DOM dependence, so it should run as a script; the manifest needs a Firefox variant.
- [ ] **Extension ID:** add `browser_specific_settings.gecko.id` (e.g. `rawk-on@ry-ops.dev`) and a `strict_min_version`.
- [ ] **Login redirect:** `browser.identity.getRedirectURL()` returns an `https://<hash>.extensions.allizom.org/` address. TIDAL's tab-based login listens for that prefix with `webNavigation`, which Firefox supports, so it should carry over; Spotify's `launchWebAuthFlow` is supported too. Both need a real test.
- [ ] **CRXJS:** check whether the CRXJS version in use can emit a Firefox build; if not, build the Firefox manifest with a small post-build step that rewrites `dist/firefox/manifest.json`.
- [ ] **Site access:** Firefox MV3 treats host permissions and content-script matches as optional, so the user may have to grant access to thecurrent.org / open.spotify.com from the toolbar. Settings should check and ask.
- [ ] **AMO submission:** check Mozilla's current data-collection declaration requirements for new add-ons, upload source (the build is bundled, so reviewers may ask for it), and list on addons.mozilla.org.

Expected effort: a weekend, mostly login testing.

## 3. Safari (macOS, then maybe iOS)

Safari extensions ship inside a native app, so this is the biggest step.

- [ ] **Prototype login first.** Safari's support for `identity.launchWebAuthFlow` and its redirect URL format need testing before anything else. If it doesn't work, the fallback is the approach TIDAL login already uses: open the authorize page in a normal tab and catch the redirect with `webNavigation`. Safari has no `chromiumapp.org`-style address that never loads, so the redirect would point at a page I host (for example on ry-ops.dev) that the extension intercepts. If PKCE doesn't round-trip, this is real rework, so it goes first.
- [ ] **Apple Developer Program** ($99/year), a Mac and Xcode.
- [ ] **Convert:** `xcrun safari-web-extension-converter dist/safari/` to generate the Xcode project (macOS app + extension, iOS optional). Keep the generated project in this repo under `safari/` and regenerate only when the manifest changes.
- [ ] **Background:** check that Safari runs the MV3 service worker (non-persistent background) on the macOS versions I want to support.
- [ ] **Permissions UX:** Safari asks per site, so the first visit to The Current or Spotify needs a clear "allow Rawk On on this site" step.
- [ ] Sign, notarize and submit to the Mac App Store, with privacy labels and screenshots.
- [ ] **iOS later:** content scripts work on iOS Safari, but the The Current hover pills need a tap-friendly version first.

Expected effort: a week or two, depending on the login prototype.

## Open questions

- **Firefox:** confirm whether a Firefox build exists anywhere else.
- **One listing or many:** the Chrome Web Store copy, privacy policy and permission table (`docs/cws-listing.md`, `public/privacy.html`) should become per-store versions as each one ships.
- **Spotify terms:** if Copy to TIDAL is advertised in any store listing, Spotify's terms on scraping could come up (see ADR 0002). Same question in every store.
