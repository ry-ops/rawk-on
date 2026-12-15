import type { Tokens } from '../shared/types.ts'

// chrome.storage.local schema:
//   {provider}Tokens: Tokens        (e.g. tidalTokens, spotifyTokens)
//   dailyPlaylists: { [key]: { id: string, trackIds: string[] } }
//   copiedPlaylists: { [sourceKey]: CopyLink }   (e.g. "spotify:3h9MgrbswlL8K7Mav7l9eK")

export interface DailyPlaylist {
  id: string
  trackIds: string[]
}

// ── Token storage (provider-keyed) ───────────────────────────────────────────

export async function getTokens(key: string): Promise<Tokens | null> {
  const out = await chrome.storage.local.get(key)
  return (out[key] as Tokens | undefined) ?? null
}

export async function setTokens(key: string, tokens: Tokens): Promise<void> {
  await chrome.storage.local.set({ [key]: tokens })
}

export async function clearTokens(key: string): Promise<void> {
  await chrome.storage.local.remove(key)
}

// ── Daily playlist + local dedup set ────────────────────────────────────────

async function readMap(): Promise<Record<string, DailyPlaylist>> {
  const out = await chrome.storage.local.get('dailyPlaylists')
  return (out['dailyPlaylists'] as Record<string, DailyPlaylist>) ?? {}
}

async function writeMap(map: Record<string, DailyPlaylist>): Promise<void> {
  await chrome.storage.local.set({ dailyPlaylists: map })
}

export async function getDaily(key: string): Promise<DailyPlaylist | null> {
  return (await readMap())[key] ?? null
}

export async function setDaily(
  key: string,
  id: string,
  trackIds: string[] = [],
): Promise<void> {
  const map = await readMap()
  map[key] = { id, trackIds }
  await writeMap(map)
}

export async function recordAddedTrack(key: string, trackId: string): Promise<void> {
  await recordAddedTracks(key, [trackId])
}

export async function recordAddedTracks(key: string, trackIds: string[]): Promise<void> {
  const map = await readMap()
  const entry = map[key]
  if (!entry) return
  for (const id of trackIds) {
    if (!entry.trackIds.includes(id)) entry.trackIds.push(id)
  }
  await writeMap(map)
}

export async function dropDaily(key: string): Promise<void> {
  const map = await readMap()
  delete map[key]
  await writeMap(map)
}

/** Remove all cached daily playlists for one provider (keys like "tidal·2026-06-27"). */
export async function clearDaily(providerId: string): Promise<number> {
  const map = await readMap()
  let removed = 0
  for (const key of Object.keys(map)) {
    if (key.startsWith(`${providerId}·`)) { delete map[key]; removed++ }
  }
  if (removed) await writeMap(map)
  return removed
}

/**
 * One-time migration: drop legacy entries saved before cache keys were
 * provider-scoped. Any key not prefixed with a known provider id (e.g. a bare
 * "2026-06-27") could hold the wrong service's playlist id, so purge it.
 */
export async function purgeLegacyDaily(knownProviderIds: string[]): Promise<number> {
  const map = await readMap()
  let removed = 0
  for (const key of Object.keys(map)) {
    if (!knownProviderIds.some((id) => key.startsWith(`${id}·`))) { delete map[key]; removed++ }
  }
  if (removed) await writeMap(map)
  return removed
}

// ── Copy to TIDAL: source playlist → TIDAL playlist links ───────────────────
// Remembering which TIDAL playlist a Spotify playlist went to is what turns a
// second "Copy to TIDAL" into a sync: add only what's new, never a second copy.

export interface CopyLink {
  /** The TIDAL playlist this source playlist was copied to. */
  tidalId: string
  /** Source playlist name at the last run (for display only). */
  name: string
  /** Every TIDAL track id Rawk On has added to that playlist. A song in here
   *  that's no longer on the TIDAL playlist was removed there on purpose, so a
   *  sync leaves it out. */
  addedIds: string[]
  /** Source-row key (see copyRowKey) → matched TIDAL track id, so a re-run
   *  skips searching songs it already matched. Misses aren't cached; they're
   *  searched again in case TIDAL has added them since. */
  matches: Record<string, string>
  createdAt: number
  syncedAt: number
}

async function readLinks(): Promise<Record<string, CopyLink>> {
  const out = await chrome.storage.local.get('copiedPlaylists')
  return (out['copiedPlaylists'] as Record<string, CopyLink>) ?? {}
}

export function copyLinkKey(source: string, sourceId: string): string {
  return `${source}:${sourceId}`
}

export async function getCopyLink(key: string): Promise<CopyLink | null> {
  return (await readLinks())[key] ?? null
}

export async function setCopyLink(key: string, link: CopyLink): Promise<void> {
  const map = await readLinks()
  map[key] = link
  await chrome.storage.local.set({ copiedPlaylists: map })
}

export async function dropCopyLink(key: string): Promise<void> {
  const map = await readLinks()
  if (!(key in map)) return
  delete map[key]
  await chrome.storage.local.set({ copiedPlaylists: map })
}
