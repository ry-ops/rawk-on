// Pure helpers for syncing a copied playlist (Copy to TIDAL, second run on).
// No chrome.* or fetch here, so the rules are easy to check in isolation.

import type { TrackInfo } from './types.ts'

/** Stable key for one source row, used to reuse an earlier TIDAL match
 *  instead of searching again. Same song, same key, run after run. */
export function copyRowKey(tr: TrackInfo): string {
  const norm = (v: unknown): string => String(v ?? '').normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim()
  return [tr.artist, tr.title, tr.album, tr.durationMs].map(norm).join('␟')
}

export interface SyncPlan {
  /** TIDAL ids to append, in source-playlist order, each once. */
  toAdd: string[]
  /** Matched songs already on the TIDAL playlist (or repeated in the source). */
  alreadyThere: number
  /** Matched songs Rawk On added before that are gone from the TIDAL
   *  playlist now, so someone removed them there. Left out on purpose. */
  keptRemoved: number
}

/**
 * Decide what a sync adds. `matched` is the source playlist in order, with
 * the TIDAL id each row matched (misses are left out before this is called).
 * Never removes anything and never re-adds a song that was taken off the
 * TIDAL playlist after Rawk On put it there.
 */
export function planSync(
  matched: string[],
  onTidalNow: ReadonlySet<string>,
  addedBefore: ReadonlySet<string>,
): SyncPlan {
  const toAdd: string[] = []
  const queued = new Set<string>()
  let alreadyThere = 0
  let keptRemoved = 0
  for (const id of matched) {
    if (onTidalNow.has(id) || queued.has(id)) alreadyThere++
    else if (addedBefore.has(id)) keptRemoved++
    else { queued.add(id); toAdd.push(id) }
  }
  return { toAdd, alreadyThere, keptRemoved }
}
