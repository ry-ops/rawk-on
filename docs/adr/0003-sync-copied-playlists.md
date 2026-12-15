# ADR 0003: A second Copy to TIDAL syncs instead of copying again

## Status

Accepted — 2026-12-15

## Context

Copy to TIDAL (v1.2.0, [ADR 0002](0002-read-spotify-playlists-from-the-page.md))
always made a new TIDAL playlist. Spotify playlists keep changing, and the
thing I actually want each week is "put the new songs on the TIDAL one", not a
second playlist with the same name.

Questions that needed an answer:

1. How does Rawk On know which TIDAL playlist a Spotify playlist went to?
2. What counts as "new"?
3. What about songs I took off the TIDAL playlist, or added there myself?
4. What if the TIDAL playlist was deleted?

## Decision

- **Remember the link locally.** After a copy, `chrome.storage.local`
  `copiedPlaylists["spotify:<playlist id>"]` holds the TIDAL playlist id, the
  TIDAL track ids Rawk On has added there (`addedIds`), and the TIDAL match for
  each Spotify row (`matches`, keyed by artist + title + album + length). The
  link is saved as soon as the TIDAL playlist exists and updated after every
  batch of 100 adds, so a copy that fails part way syncs into the same
  playlist next time instead of making a second one.
- **The button says what it will do.** On a playlist that has a link, the
  Spotify page shows **Sync to TIDAL** instead of **Copy to TIDAL**. Looking
  the link up is local only, no TIDAL call.
- **Read TIDAL first, then compare by TIDAL track id.** A sync reads the TIDAL
  playlist's items (`GET /playlists/{id}/relationships/items`, all cursor
  pages), matches the Spotify rows (reusing cached matches, searching only
  rows it hasn't matched before, misses included), then adds a matched song
  only when it is:
  - not on the TIDAL playlist now, and
  - not in `addedIds` (if Rawk On added it before and it's gone, someone
    removed it on TIDAL on purpose, so it stays removed).
  New songs go at the end, in Spotify order, each once. The pure rule lives in
  `src/shared/sync.ts` (`planSync`).
- **Never remove anything from TIDAL.** Songs dropped from the Spotify
  playlist, and songs added by hand on TIDAL, are left alone.
- **Deleted TIDAL playlist → fresh copy.** If reading it returns 404, the link
  is dropped and the run creates a new playlist, and the result card says so.
  Deleting the TIDAL playlist is also the way to start over on purpose.

## Consequences

- Weekly syncs are cheap: one paged read of the TIDAL playlist plus searches
  only for rows that are new or missed last time.
- A wrong match is cached too. If a song matched the wrong TIDAL version, a
  sync won't fix it; remove it on TIDAL and add the right one by hand (the
  removal sticks).
- Links live in one browser's local storage. Another browser or machine
  doesn't know about them and will make a new TIDAL playlist on its first run.
- No reordering: if songs move around on Spotify, the TIDAL order stays as it
  was, with new songs at the end.
- Reading playlist items is a new TIDAL endpoint for Rawk On. If syncs start
  failing while first copies still work, check it first (ADR 0001).
