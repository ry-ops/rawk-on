# ADR 0002: Read Spotify playlists from the page for Copy to TIDAL

## Status

Accepted — 2026-12-15

## Context

Rawk On 1.2.0 adds **Copy to TIDAL**: take a Spotify playlist and rebuild it
as a new TIDAL playlist. The TIDAL half already exists (PKCE login, search,
`shared/match.ts` scoring, playlist writes). The open question was how to
read the Spotify playlist.

Options considered:

1. **Spotify Web API** (`GET /playlists/{id}/items`). Gives ISRCs, which would
   make TIDAL matching near-exact. But it needs a Spotify developer app; the
   app owner needs Premium; new apps are in development mode with a small
   allowlist of users; some playlists (Spotify's own algorithmic mixes) aren't
   readable at all. That's a lot of setup for someone who only wants to move
   a playlist *off* Spotify.
2. **Screenshot + OCR.** Avoids the API but loses album and length, misreads
   text, and is still reading Spotify's page, only worse.
3. **Read the playlist page the user has open** (a content script, the same
   shape as Rawk On's The Current integration). No Spotify app, no Spotify
   login. Title, artists, album and length are all on the row.

## Decision

Option 3. A content script on `open.spotify.com` adds a **Copy to TIDAL**
button on playlist pages. On click it:

- scrolls the virtualized track grid from the top and collects rows by
  `aria-rowindex`, checking against the grid's `aria-rowcount`
  (`src/content/spotify-extract.ts`);
- keeps every Spotify selector in one file with fallbacks
  (`src/content/spotify-selectors.ts`), like `selectors.ts` for The Current;
- sends the tracks to the service worker over a port (`COPY_PORT`), which
  streams progress back and keeps the MV3 worker alive for long copies;
- matches with the existing scoring plus a new **duration tie-breaker**
  (`durationScore`, at most 0.8 points, so it can't outweigh an album match),
  after dropping Spotify's ` - Remastered 2011` style suffixes;
- creates the TIDAL playlist only after matching, and only if something
  matched; returns the misses for the result card.

Copy to TIDAL always writes to TIDAL, whichever provider is active for The
Current pages. The existing Spotify *write* provider is untouched.

## Consequences

- No ISRC, so matching is the same fuzzy scoring the Add buttons use. Length
  helps pick the right master among same-titled versions; misses are shown,
  never silently replaced.
- Spotify's markup will change. When the button stops appearing or reads
  zero rows, run `__rawkSpotifySelfTest()` on a playlist page and fix
  `spotify-selectors.ts` first (the same habit ADR 0001 sets for API drift).
- Reading the page is fine for one person copying their own view. A Chrome
  Web Store listing that advertises it may draw attention under Spotify's
  developer and user terms, which restrict scraping. Weigh that before the
  feature goes in the store listing copy.
- Adding the `open.spotify.com` content script is a new site-access
  permission. Store installs will ask existing users to approve it on update.
