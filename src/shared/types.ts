export type { StreamInfo } from './streams.ts'
import type { StreamInfo } from './streams.ts'

export interface TrackInfo {
  title: string
  artist: string
  /** Album, when the card exposes it — improves TIDAL match accuracy. */
  album?: string
  /** The Current's own song_id (from the /song/ link), for stable dedup. */
  currentSongId?: string
  /** Track length in ms, when the source page shows it (Spotify does) — a
   *  tie-breaker between otherwise equal candidates. */
  durationMs?: number
}

export interface Tokens {
  accessToken: string
  refreshToken: string
  /** Epoch ms when the access token expires. */
  expiresAt: number
  /** Spotify only: the authenticated user's Spotify ID, needed to create playlists. */
  userId?: string
}

export interface AuthState {
  connected: boolean
  provider?: 'tidal' | 'spotify'
  /** Display name / id of the connected user, if known. */
  user?: string
}

// ── Messages: content/popup → background ────────────────────────────────────

export type Message =
  | { type: 'ADD_TRACK'; track: TrackInfo; stream: StreamInfo }
  | { type: 'GET_AUTH_STATE' }
  | { type: 'LOGIN' }
  | { type: 'LOGOUT' }
  | { type: 'GET_REDIRECT_URI' }
  | { type: 'SEARCH_DEBUG'; query: string }
  | { type: 'ADD_HOUR'; date: string; hourLabel: string; tracks: TrackInfo[]; stream: StreamInfo }
  | { type: 'CLEAR_CACHE'; provider: 'tidal' | 'spotify' }
  | { type: 'GET_COPY_LINK'; source: 'spotify'; sourceId: string }

// ── Playlist copy: Spotify page → new TIDAL playlist ────────────────────────
// Runs over a long-lived port (COPY_PORT) rather than one sendMessage, so the
// service worker can stream progress while it matches a few hundred tracks.

export const COPY_PORT = 'rawk-copy-playlist'

/** One track read off the source playlist page, in playlist order. */
export interface SourceTrack extends TrackInfo {
  /** 1-based position in the source playlist. */
  position: number
}

export type CopyPortRequest = {
  type: 'COPY_PLAYLIST'
  source: 'spotify'
  /** The source playlist's own id (from its URL). A playlist copied before is
   *  synced into the same TIDAL playlist instead of copied again. */
  sourceId: string
  /** Name of the source playlist; the new TIDAL playlist gets the same name. */
  name: string
  tracks: SourceTrack[]
}

/** Whether a source playlist has been copied to TIDAL before. */
export interface CopyLinkResult {
  linked: boolean
  playlistUrl?: string
}

export interface CopyMiss {
  position: number
  title: string
  artist: string
}

export type CopyPlaylistResult =
  | {
      ok: true
      /** 'created': a new TIDAL playlist (first copy, or the old one was
       *  deleted). 'synced': songs added to the TIDAL playlist from last time. */
      mode: 'created' | 'synced'
      /** Absent when nothing matched, so no empty playlist was created. */
      playlistId?: string
      playlistUrl?: string
      /** Songs added this run. */
      added: number
      total: number
      notFound: CopyMiss[]
      /** Sync only: matched songs already on the TIDAL playlist. */
      alreadyThere: number
      /** Sync only: songs Rawk On added before that were removed on TIDAL since;
       *  left out rather than added back. */
      keptRemoved: number
      /** True when this source was copied before but that TIDAL playlist is
       *  gone, so a new one was created. */
      recreated: boolean
      ms: number
    }
  | { ok: false; error: string; needsAuth?: boolean }

export type CopyPortMessage =
  | { type: 'progress'; phase: 'matching' | 'adding'; done: number; total: number }
  | { type: 'result'; result: CopyPlaylistResult }

export interface SearchHit {
  rank: number
  id: string
  title?: string
  artists?: string
  album?: string
}
export type SearchDebugResult =
  | { ok: true; query: string; count: number; top: SearchHit[] }
  | { ok: false; error: string }

export type AddTrackResult =
  | {
      ok: true
      status: 'added' | 'duplicate'
      playlistId: string
      playlistUrl?: string
      matched: TrackInfo
      /** Title of the TIDAL track we actually matched (so mismatches show). */
      matchedTitle?: string
      /** End-to-end time for the add, in ms. */
      ms: number
    }
  | { ok: false; error: string; needsAuth?: boolean }

export type AddHourResult =
  | {
      ok: true
      playlistId: string
      playlistUrl?: string
      added: number
      duplicates: number
      notFound: string[]
      total: number
      ms: number
    }
  | { ok: false; error: string; needsAuth?: boolean }

export type AuthResult =
  | { ok: true; state: AuthState }
  | { ok: false; error: string }

export type ClearCacheResult =
  | { ok: true; removed: number }
  | { ok: false; error: string }

export type RedirectUriResult = { redirectUri: string }
