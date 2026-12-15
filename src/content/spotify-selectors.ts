// ─────────────────────────────────────────────────────────────────────────────
// Selectors for open.spotify.com playlist pages (the web player). Same idea as
// selectors.ts: each entry is a list of candidates tried in order, so when
// Spotify reshuffles its markup we degrade instead of breaking outright.
//
// UNVERIFIED against the live page from where this was written — these follow
// the web player's long-standing data-testid / ARIA grid structure:
//
//   <div data-testid="playlist-tracklist" role="grid" aria-rowcount="251">
//     <div role="row" aria-rowindex="1">…column headers…</div>
//     <div role="row" aria-rowindex="2">                       ← track #1
//       <div data-testid="tracklist-row">
//         <div role="gridcell" aria-colindex="1">1</div>
//         <div role="gridcell" aria-colindex="2">
//           <a data-testid="internal-track-link" href="/track/…"><div>Title</div></a>
//           <span><a href="/artist/…">Artist</a>, <a href="/artist/…">Artist 2</a></span>
//         </div>
//         <div role="gridcell" aria-colindex="3"><a href="/album/…">Album</a></div>
//         <div role="gridcell" aria-colindex="4">Date added</div>
//         <div role="gridcell" aria-colindex="5">3:45</div>      ← duration
//       </div>
//     </div>
//   </div>
//
// The list is virtualized: only the rows near the viewport exist in the DOM,
// which is why spotify-extract.ts scrolls and collects by aria-rowindex.
//
// Tune by running __rawkSpotifySelfTest() in the page console.
// ─────────────────────────────────────────────────────────────────────────────

export const SPOTIFY_SELECTORS = {
  // The playlist's own track grid (not the "Recommended" list under it).
  tracklist: ['[data-testid="playlist-tracklist"]', '[role="grid"][aria-rowcount]'],
  // One row of that grid. aria-rowindex is 1-based and row 1 is the header.
  row: ['[role="row"][aria-rowindex]'],
  // The track's own link; its text is the title. Rows without one are podcast
  // episodes, local files or rows still loading.
  titleLink: ['a[data-testid="internal-track-link"]', 'a[href*="/track/"]'],
  // Every artist credited on the row, in order.
  artistLinks: ['a[href*="/artist/"]'],
  albumLink: ['a[href*="/album/"]'],
  // Cells, searched from the last one back for an m:ss duration.
  cells: ['[role="gridcell"]'],
  // Playlist name in the page header. document.title is the fallback.
  playlistName: ['[data-testid="entityTitle"] h1', '[data-testid="entityTitle"]', 'main h1'],
  // Row of Play / Follow / ⋯ buttons under the header; the Copy to TIDAL pill
  // goes here, else it floats top-right.
  actionBar: ['[data-testid="action-bar-row"]', '[data-testid="action-bar"]'],
} as const
