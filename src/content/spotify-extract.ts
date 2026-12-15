// Read every track of the Spotify playlist page the user is looking at.
//
// No Spotify API, no Spotify login: this reads the same rows the user can see.
// The web player virtualizes the list (only rows near the viewport exist in the
// DOM), so we walk it from the top, scrolling the last rendered row into view
// and collecting rows by their aria-rowindex until we have them all.

import type { SourceTrack } from '../shared/types.ts'
import { clockDurationMs } from '../shared/match.ts'
import { pick, pickAll } from './selectors.ts'
import { SPOTIFY_SELECTORS as S } from './spotify-selectors.ts'

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))

function clean(text: string | null | undefined): string {
  return (text ?? '').replace(/\s+/g, ' ').trim()
}

/** /playlist/<id> → id, or null when this isn't a playlist page. */
export function playlistIdFromUrl(href = location.href): string | null {
  return new URL(href).pathname.match(/^\/(?:intl-[a-z-]+\/)?playlist\/([A-Za-z0-9]+)/)?.[1] ?? null
}

export function findTracklist(): HTMLElement | null {
  return pick(document, S.tracklist)
}

/** The playlist's name from its header, else from "<name> - playlist by … | Spotify". */
export function playlistName(): string {
  const fromHeader = clean(pick(document, S.playlistName)?.textContent)
  if (fromHeader) return fromHeader
  const fromTitle = clean(document.title.replace(/\s*\|\s*Spotify\s*$/i, '').replace(/\s+-\s+playlist by .*$/i, ''))
  return fromTitle || 'Spotify playlist'
}

/** How many tracks the playlist says it has (aria-rowcount minus the header row). */
export function expectedCount(list: HTMLElement): number | null {
  const n = Number(list.getAttribute('aria-rowcount'))
  return Number.isFinite(n) && n > 1 ? n - 1 : null
}

function rowIndex(row: HTMLElement): number {
  return Number(row.getAttribute('aria-rowindex'))
}

/** Read one row. Returns null for rows with no track link (episodes, local
 *  files, header, or a placeholder that hasn't loaded yet). */
export function readRow(row: HTMLElement): Omit<SourceTrack, 'position'> | null {
  const title = clean(pick(row, S.titleLink)?.textContent)
  const artists = pickAll(row, S.artistLinks).map((a) => clean(a.textContent)).filter(Boolean)
  if (!title || !artists.length) return null

  const album = clean(pick(row, S.albumLink)?.textContent) || undefined

  let durationMs: number | undefined
  const cells = pickAll(row, S.cells)
  for (let i = cells.length - 1; i >= 0 && durationMs === undefined; i--) {
    durationMs = clockDurationMs(clean(cells[i].textContent))
  }

  // The first credited artist is the one to search on; featured artists in the
  // query tend to push TIDAL's direct hits toward compilations.
  return { title, artist: artists[0], album, durationMs }
}

export interface ReadProgress {
  read: number
  expected: number | null
}

export interface ReadResult {
  tracks: SourceTrack[]
  expected: number | null
  /** Rows we saw but couldn't read (episodes, local files, never loaded). */
  unreadable: number[]
}

/**
 * Scroll the track list from top to bottom and collect every row.
 * `stillHere` lets the caller abort if the user navigates to another playlist.
 */
export async function readAllTracks(
  onProgress: (p: ReadProgress) => void,
  stillHere: () => boolean,
): Promise<ReadResult> {
  const list = findTracklist()
  if (!list) throw new Error('Couldn’t find the track list on this page.')

  const expected = expectedCount(list)
  const read = new Map<number, Omit<SourceTrack, 'position'>>()
  const seen = new Set<number>()

  const collect = (): HTMLElement | null => {
    let last: HTMLElement | null = null
    for (const row of pickAll(list, S.row)) {
      const idx = rowIndex(row)
      if (!Number.isFinite(idx) || idx < 2) continue // header row is 1
      seen.add(idx)
      if (!read.has(idx)) {
        const t = readRow(row)
        if (t) read.set(idx, t)
      }
      if (!last || idx > rowIndex(last)) last = row
    }
    return last
  }

  // Start from the top: the user may already be scrolled halfway down.
  list.scrollIntoView({ block: 'start' })
  await sleep(400)

  let stalls = 0
  let prevSize = -1
  for (let step = 0; step < 2000; step++) {
    if (!stillHere()) throw new Error('You left the playlist page, so I stopped reading it.')
    const last = collect()
    onProgress({ read: read.size, expected })

    if (expected !== null && read.size >= expected) break
    if (seen.size === prevSize) {
      // Nothing new rendered: either we're at the end or rows are still
      // loading. Once every row has been seen, ~1 s is enough for stragglers
      // to fill in (the rest are episodes or local files); otherwise give it
      // ~3 s of no progress before calling it done.
      ++stalls
      if (expected !== null && seen.size >= expected && stalls >= 4) break
      if (stalls >= 12) break
    } else {
      stalls = 0
      prevSize = seen.size
    }
    last?.scrollIntoView({ block: 'start' })
    await sleep(250)
  }

  const indices = [...read.keys()].sort((a, b) => a - b)
  const tracks: SourceTrack[] = indices.map((idx) => ({ ...read.get(idx)!, position: idx - 1 }))
  const unreadable = [...seen].filter((idx) => !read.has(idx)).sort((a, b) => a - b).map((idx) => idx - 1)

  // Put the user back at the top of the list rather than at the bottom.
  list.scrollIntoView({ block: 'start' })
  return { tracks, expected, unreadable }
}
