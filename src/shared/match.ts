/** Normalize for comparison: lowercase, strip diacritics, parentheticals,
 *  "feat. …", and punctuation. */
export function norm(s: string): string {
  return s
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/&/g, ' and ')
    .replace(/\bfeat\.?\b.*$/g, ' ')
    .replace(/\([^)]*\)|\[[^\]]*\]/g, ' ')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
}

/** 0 = no relation, 4 = exact. */
export function titleScore(want: string, cand: string): number {
  const w = norm(want)
  const c = norm(cand)
  if (!w || !c) return 0
  if (c === w) return 4
  if (c.startsWith(w) || w.startsWith(c)) return 3
  if (c.includes(w) || w.includes(c)) return 2
  return 0
}

/** 0–2 across the candidate's artist list. */
export function artistScore(want: string, cands: string[]): number {
  const w = norm(want)
  const cs = cands.map(norm)
  if (cs.some((a) => a === w)) return 2
  if (cs.some((a) => a && (a.includes(w) || w.includes(a)))) return 1
  return 0
}

/** 0–2; 0 when either side is missing. */
export function albumScore(want: string | undefined, cand: string | undefined): number {
  if (!want || !cand) return 0
  const w = norm(want)
  const c = norm(cand)
  if (!w || !c) return 0
  if (c === w) return 2
  if (c.includes(w) || w.includes(c)) return 1
  return 0
}

/** 0–2; 0 when either side is missing. Within 3 s is the same recording as
 *  far as we can tell; within 10 s is probably a different master of it. */
export function durationScore(wantMs: number | undefined, candMs: number | undefined): number {
  if (!wantMs || !candMs) return 0
  const diff = Math.abs(wantMs - candMs)
  if (diff <= 3_000) return 2
  if (diff <= 10_000) return 1
  return 0
}

/** Drop trailing " - Remastered 2011" / " - Live" style version tags that
 *  Spotify appends to titles, so the search query and scoring see the song's
 *  own name. TIDAL usually puts the same tag in parentheses, which norm()
 *  already strips. */
export function stripVersionSuffix(title: string): string {
  return title
    .replace(
      /\s+[-–]\s+(?:\d{4}\s+)?(?:remaster(?:ed)?|live|mono|stereo|single|album|radio|edit|version|mix|remix|deluxe|bonus|demo|acoustic|edition)\b.*$/i,
      '',
    )
    .trim() || title
}

/** "PT3M45S" (TIDAL's ISO 8601 track duration) → ms. */
export function isoDurationMs(iso: unknown): number | undefined {
  if (typeof iso !== 'string') return undefined
  const m = iso.match(/^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?$/)
  if (!m) return undefined
  const [, h, mi, s] = m
  const ms = ((Number(h ?? 0) * 60 + Number(mi ?? 0)) * 60 + Number(s ?? 0)) * 1000
  return ms > 0 ? Math.round(ms) : undefined
}

/** "3:45" or "1:02:03" → ms. */
export function clockDurationMs(text: string): number | undefined {
  const m = text.match(/\b(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\b/)
  if (!m) return undefined
  const [, h, mi, s] = m
  const ms = ((Number(h ?? 0) * 60 + Number(mi)) * 60 + Number(s)) * 1000
  return ms > 0 ? ms : undefined
}

export interface ScoredCandidate {
  id: string
  title?: string
  artists: string[]
  album?: string
  /** Track length in ms, when the provider returns it. */
  durationMs?: number
  rank: number
}

/** Pick the best candidate, returning null if no confident title match (score < 2).
 *  Shared by both providers — the scoring logic is provider-agnostic. */
export function bestMatch(
  want: { title: string; artist: string; album?: string; durationMs?: number },
  candidates: ScoredCandidate[],
): { id: string; title?: string } | null {
  if (!candidates.length) return null

  let best = candidates[0]
  let bestScore = -1
  let bestTitle = 0

  for (const c of candidates) {
    const ts = titleScore(want.title, c.title ?? '')
    const total =
      ts * 100 +
      artistScore(want.artist, c.artists) * 10 +
      albumScore(want.album, c.album) +
      // Tie-breaker only: at most 0.8, so it never outweighs an album match.
      durationScore(want.durationMs, c.durationMs) * 0.4 -
      c.rank * 0.001
    if (total > bestScore) {
      bestScore = total
      bestTitle = ts
      best = c
    }
  }

  if (bestTitle < 2) return null
  return { id: best.id, title: best.title }
}
