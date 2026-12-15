import { TIDAL, DEBUG, dailyPlaylistName, hourPlaylistName, localISODate } from '../shared/config.ts'
import { getSettings } from '../shared/settings.ts'
import { bestMatch, titleScore, isoDurationMs, stripVersionSuffix, type ScoredCandidate } from '../shared/match.ts'
import type { TrackInfo, Tokens, AddTrackResult, AddHourResult, SearchDebugResult, StreamInfo, SourceTrack, CopyPlaylistResult, CopyMiss, CopyPortMessage } from '../shared/types.ts'
import { getTokens, setTokens, clearTokens, getDaily, setDaily, dropDaily, recordAddedTrack, recordAddedTracks, type DailyPlaylist, copyLinkKey, getCopyLink, setCopyLink, dropCopyLink, type CopyLink } from './storage.ts'
import { copyRowKey, planSync } from '../shared/sync.ts'
import type { MusicProvider } from './provider.ts'

const TOKEN_KEY = 'tidalTokens'

class NeedsAuthError extends Error {}
class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

// ── JSON:API helpers ─────────────────────────────────────────────────────────

interface ResourceId { type: string; id: string }
interface JsonApiResource extends ResourceId {
  attributes?: Record<string, unknown>
  relationships?: Record<string, { data?: ResourceId | ResourceId[] }>
}
interface JsonApiDoc {
  data?: JsonApiResource | JsonApiResource[]
  included?: JsonApiResource[]
  links?: { next?: string; meta?: { nextCursor?: string } }
}

function relIds(rel?: { data?: ResourceId | ResourceId[] }): string[] {
  const d = rel?.data
  return (Array.isArray(d) ? d : d ? [d] : []).map((x) => x.id)
}

// ── Shared utils ─────────────────────────────────────────────────────────────

const sleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms))

async function timed<T>(fn: () => Promise<T>): Promise<[T, number]> {
  const t = performance.now()
  return [await fn(), performance.now() - t]
}

async function mapLimit<T, R>(items: T[], limit: number, fn: (item: T) => Promise<R>): Promise<R[]> {
  const results = new Array<R>(items.length)
  let next = 0
  async function worker(): Promise<void> {
    while (next < items.length) { const i = next++; results[i] = await fn(items[i]) }
  }
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, () => worker()))
  return results
}

// ── PKCE helpers ─────────────────────────────────────────────────────────────

function base64UrlEncode(bytes: ArrayBuffer): string {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}

function randomVerifier(): string {
  return base64UrlEncode(crypto.getRandomValues(new Uint8Array(64)).buffer)
}

async function challengeFor(verifier: string): Promise<string> {
  return base64UrlEncode(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)))
}

// ── Tab-based authorize ───────────────────────────────────────────────────────
//
// TIDAL gates login.tidal.com/authorize behind DataDome bot protection, which
// returns 403 inside chrome.identity.launchWebAuthFlow's isolated popup (no real
// cookies, can't run the JS challenge) → "Authorization page could not be loaded."
//
// So we open the authorize page in a NORMAL tab instead: it carries the user's
// real TIDAL/DataDome cookies and can run the challenge, then we intercept the
// redirect to the chromiumapp.org URI (which never actually loads) via
// webNavigation.onBeforeNavigate to capture the auth code, and close the tab.
function authorizeViaTab(authUrl: string, redirectPrefix: string): Promise<string> {
  return new Promise<string>((resolve, reject) => {
    let settled = false
    let authTabId: number | undefined

    const filter = { url: [{ urlPrefix: redirectPrefix }] }

    const finish = (run: () => void): void => {
      if (settled) return
      settled = true
      chrome.webNavigation.onBeforeNavigate.removeListener(onNavigate)
      chrome.webNavigation.onCommitted.removeListener(onNavigate)
      chrome.tabs.onRemoved.removeListener(onRemoved)
      if (authTabId !== undefined) void chrome.tabs.remove(authTabId).catch(() => {})
      run()
    }

    const onNavigate = (details: { tabId: number; frameId: number; url: string }): void => {
      if (details.frameId !== 0) return // top frame only
      if (authTabId !== undefined && details.tabId !== authTabId) return
      if (!details.url.startsWith(redirectPrefix)) return
      finish(() => resolve(details.url))
    }

    const onRemoved = (tabId: number): void => {
      if (tabId === authTabId) finish(() => reject(new Error('Login was cancelled.')))
    }

    chrome.webNavigation.onBeforeNavigate.addListener(onNavigate, filter)
    chrome.webNavigation.onCommitted.addListener(onNavigate, filter)
    chrome.tabs.onRemoved.addListener(onRemoved)

    chrome.tabs.create({ url: authUrl, active: true })
      .then((tab) => { authTabId = tab.id })
      .catch((err) => finish(() => reject(err instanceof Error ? err : new Error(String(err)))))
  })
}

// ── TidalProvider ────────────────────────────────────────────────────────────

export class TidalProvider implements MusicProvider {
  readonly id = 'tidal' as const
  readonly label = 'TIDAL'

  redirectUri(): string {
    return chrome.identity.getRedirectURL()
  }

  // ── Auth ──────────────────────────────────────────────────────────────────

  async login(): Promise<void> {
    const { tidalClientId: clientId } = await getSettings()
    if (!clientId) throw new Error('No TIDAL client ID set. Open Settings first.')

    const verifier = randomVerifier()
    const challenge = await challengeFor(verifier)
    const redirect = this.redirectUri()

    const authUrl = new URL(TIDAL.authorizeUrl)
    authUrl.searchParams.set('response_type', 'code')
    authUrl.searchParams.set('client_id', clientId)
    authUrl.searchParams.set('redirect_uri', redirect)
    authUrl.searchParams.set('scope', TIDAL.scopes.join(' '))
    authUrl.searchParams.set('code_challenge_method', 'S256')
    authUrl.searchParams.set('code_challenge', challenge)

    if (DEBUG) console.log('[rawk-on] tidal auth url', authUrl.toString())

    // Normal tab (not launchWebAuthFlow) so DataDome's bot challenge can clear.
    const responseUrl = await authorizeViaTab(authUrl.toString(), redirect)
    if (!responseUrl) throw new Error('Login was cancelled.')

    const returned = new URL(responseUrl)
    const error = returned.searchParams.get('error')
    if (error) throw new Error(`TIDAL denied: ${error} ${returned.searchParams.get('error_description') ?? ''}`)

    const code = returned.searchParams.get('code')
    if (!code) throw new Error('No auth code returned from TIDAL.')

    const body = new URLSearchParams({
      grant_type: 'authorization_code',
      code,
      redirect_uri: redirect,
      client_id: clientId,
      code_verifier: verifier,
    })
    const res = await fetch(TIDAL.tokenUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body,
    })
    if (!res.ok) throw new Error(`Token exchange failed (${res.status}): ${await res.text()}`)

    const json = await res.json() as { access_token: string; refresh_token: string; expires_in: number }
    await setTokens(TOKEN_KEY, {
      accessToken: json.access_token,
      refreshToken: json.refresh_token,
      expiresAt: Date.now() + json.expires_in * 1000,
    })
  }

  async logout(): Promise<void> {
    await clearTokens(TOKEN_KEY)
  }

  async isConnected(): Promise<boolean> {
    return (await getTokens(TOKEN_KEY)) !== null
  }

  private async getAccessToken(): Promise<string | null> {
    let tokens = await getTokens(TOKEN_KEY)
    if (!tokens) return null
    if (Date.now() > tokens.expiresAt - 60_000) tokens = await this.refresh(tokens)
    return tokens.accessToken
  }

  private async refresh(tokens: Tokens): Promise<Tokens> {
    const { tidalClientId: clientId } = await getSettings()
    const res = await fetch(TIDAL.tokenUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        grant_type: 'refresh_token',
        refresh_token: tokens.refreshToken,
        client_id: clientId,
      }),
    })
    if (!res.ok) { await clearTokens(TOKEN_KEY); throw new Error('SESSION_EXPIRED') }
    const json = await res.json() as { access_token: string; refresh_token?: string; expires_in: number }
    const next: Tokens = {
      accessToken: json.access_token,
      refreshToken: json.refresh_token ?? tokens.refreshToken,
      expiresAt: Date.now() + json.expires_in * 1000,
    }
    await setTokens(TOKEN_KEY, next)
    return next
  }

  // ── API client ────────────────────────────────────────────────────────────

  private async api(
    path: string,
    init: RequestInit & { query?: Record<string, string> } = {},
    attempt = 0,
  ): Promise<JsonApiDoc> {
    const token = await this.getAccessToken()
    if (!token) throw new NeedsAuthError('Not connected to TIDAL.')

    const url = new URL(TIDAL.apiBase + path)
    url.searchParams.set('countryCode', TIDAL.countryCode)
    for (const [k, v] of Object.entries(init.query ?? {})) url.searchParams.set(k, v)

    const headers: Record<string, string> = {
      Authorization: `Bearer ${token}`,
      Accept: 'application/vnd.api+json',
      ...(init.body ? { 'Content-Type': 'application/vnd.api+json' } : {}),
      ...(init.headers as Record<string, string>),
    }

    const res = await fetch(url.toString(), { ...init, headers })
    if (DEBUG) console.log('[rawk-on/tidal]', init.method ?? 'GET', url.pathname, res.status)

    if (res.status === 429 && attempt < 5) {
      const ra = Number(res.headers.get('Retry-After'))
      const waitMs = Number.isFinite(ra) && ra > 0 ? ra * 1000 : Math.min(8000, 400 * 2 ** attempt)
      if (DEBUG) console.log(`[rawk-on/tidal] 429 — retry in ${waitMs}ms`)
      await sleep(waitMs)
      return this.api(path, init, attempt + 1)
    }

    if (res.status === 401) throw new NeedsAuthError('TIDAL session expired.')

    const text = await res.text()
    const json = text ? (JSON.parse(text) as JsonApiDoc) : {}
    if (!res.ok) {
      if (DEBUG) console.error('[rawk-on/tidal] error', res.status, text)
      throw new ApiError(res.status, `TIDAL ${res.status}: ${text.slice(0, 300)}`)
    }
    return json
  }

  // ── Search ────────────────────────────────────────────────────────────────

  private async searchTrackId(track: TrackInfo): Promise<{ id: string; title?: string } | null> {
    const query = `${track.artist} ${track.title}`.trim()
    // /searchResults/{id} (query-as-path-param) was retired by TIDAL — searchSuggestions'
    // directHits relationship is the current replacement for resolving a free-text query.
    const doc = await this.api('/searchSuggestions', {
      query: { 'filter[query]': query, include: 'directHits,directHits.artists,directHits.albums' },
    })

    const data = Array.isArray(doc.data) ? doc.data[0] : doc.data
    const rel = data?.relationships?.directHits?.data
    const ranked = (Array.isArray(rel) ? rel : rel ? [rel] : []).filter((r) => r.type === 'tracks')

    const included = doc.included ?? []
    const trackById = new Map(included.filter((r) => r.type === 'tracks').map((r) => [r.id, r]))
    const nameById = new Map(included.filter((r) => r.type === 'artists').map((r) => [r.id, r.attributes?.name as string | undefined]))
    const albumById = new Map(included.filter((r) => r.type === 'albums').map((r) => [r.id, r.attributes?.title as string | undefined]))

    const candidates: ScoredCandidate[] = (ranked.length ? ranked : included.filter((r) => r.type === 'tracks'))
      .slice(0, 12)
      .map((r, i) => {
        const tr = trackById.get(r.id)
        const artists = relIds(tr?.relationships?.artists).map((id) => nameById.get(id)).filter((n): n is string => Boolean(n))
        const album = relIds(tr?.relationships?.albums).map((id) => albumById.get(id)).filter(Boolean)[0] as string | undefined
        return { id: r.id, title: tr?.attributes?.title as string | undefined, artists, album, durationMs: isoDurationMs(tr?.attributes?.duration), rank: i }
      })

    const match = bestMatch(track, candidates)
    if (DEBUG && match) {
      const c = candidates.find((x) => x.id === match.id)!
      console.log(`[rawk-on/tidal] "${track.artist} – ${track.title}" → rank${c.rank} "${match.title}" ts=${titleScore(track.title, match.title ?? '')}`)
    }
    return match
  }

  // ── Playlist ops ──────────────────────────────────────────────────────────

  private async createPlaylist(name: string, streamLabel: string, description = `Captured from ${streamLabel} via Rawk On.`): Promise<string> {
    const doc = await this.api('/playlists', {
      method: 'POST',
      body: JSON.stringify({ data: { type: 'playlists', attributes: { name, description, accessType: 'UNLISTED' } } }),
    })
    const created = Array.isArray(doc.data) ? doc.data[0] : doc.data
    if (!created?.id) throw new Error('Playlist creation returned no id.')
    return created.id
  }

  private async ensurePlaylist(cacheKey: string, name: string, streamLabel: string): Promise<DailyPlaylist> {
    const existing = await getDaily(cacheKey)
    if (existing) return existing
    const id = await this.createPlaylist(name, streamLabel)
    await setDaily(cacheKey, id, [])
    return { id, trackIds: [] }
  }

  private async addItems(playlistId: string, trackIds: string[]): Promise<void> {
    for (let i = 0; i < trackIds.length; i += 20) {
      const chunk = trackIds.slice(i, i + 20)
      await this.api(`/playlists/${playlistId}/relationships/items`, {
        method: 'POST',
        body: JSON.stringify({ data: chunk.map((id) => ({ type: 'tracks', id })) }),
      })
    }
  }

  private async addWithRecreate(cacheKey: string, name: string, streamLabel: string, daily: DailyPlaylist, trackIds: string[]): Promise<string> {
    try {
      await this.addItems(daily.id, trackIds)
      return daily.id
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        await dropDaily(cacheKey)
        const id = await this.createPlaylist(name, streamLabel)
        await setDaily(cacheKey, id, [])
        await this.addItems(id, trackIds)
        return id
      }
      throw err
    }
  }

  /**
   * Every track id on a TIDAL playlist, following the cursor pages. Returns
   * null when the playlist is gone (404), so a sync can fall back to creating
   * a new one. Videos on the playlist are ignored.
   *
   * GET /playlists/{id}/relationships/items, paged by links.next /
   * links.meta.nextCursor (page[cursor]). Verified against TIDAL's v2
   * reference 2026-12-15; if syncs start failing here, see ADR 0001.
   */
  private async playlistTrackIds(playlistId: string): Promise<string[] | null> {
    const ids: string[] = []
    let query: Record<string, string> = {}
    for (let page = 0; page < 200; page++) {
      let doc: JsonApiDoc
      try {
        doc = await this.api(`/playlists/${playlistId}/relationships/items`, { query })
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return null
        throw err
      }
      const data = Array.isArray(doc.data) ? doc.data : doc.data ? [doc.data] : []
      for (const r of data) if (r.type === 'tracks') ids.push(r.id)

      const next = doc.links?.next
      const cursor = doc.links?.meta?.nextCursor
      if (next) {
        // links.next may be relative to the API base; carry its query over
        // (minus countryCode, which api() always sets).
        const u = new URL(next, TIDAL.apiBase + '/')
        query = {}
        u.searchParams.forEach((v, k) => { if (k !== 'countryCode') query[k] = v })
      } else if (cursor) {
        query = { 'page[cursor]': cursor }
      } else {
        return ids
      }
      if (!data.length) return ids
    }
    return ids
  }

  playlistUrl(playlistId: string): string {
    return `https://tidal.com/playlist/${playlistId}`
  }

  // ── Public entry points ───────────────────────────────────────────────────

  async addTrack(track: TrackInfo, stream: StreamInfo): Promise<AddTrackResult> {
    const t0 = performance.now()
    try {
      const isoDate = localISODate(new Date())
      const cacheKey = `${this.id}·${stream.slug}·${isoDate}` // provider- and stream-scoped so streams/services never share a playlist
      const [[match, msSearch], [daily, msEnsure]] = await Promise.all([
        timed(() => this.searchTrackId(track)),
        timed(() => this.ensurePlaylist(cacheKey, dailyPlaylistName(isoDate, stream.label), stream.label)),
      ])

      if (!match) return { ok: false, error: `No TIDAL match for "${track.artist} – ${track.title}".` }

      if (daily.trackIds.includes(match.id)) {
        if (DEBUG) console.log(`[rawk-on/tidal] timing search=${Math.round(msSearch)}ms ensure=${Math.round(msEnsure)}ms add=0ms`)
        return { ok: true, status: 'duplicate', playlistId: daily.id, playlistUrl: this.playlistUrl(daily.id), matched: track, matchedTitle: match.title, ms: Math.round(performance.now() - t0) }
      }

      let playlistId: string, msAdd: number
      try {
        ;[playlistId, msAdd] = await timed(() => this.addWithRecreate(cacheKey, dailyPlaylistName(isoDate, stream.label), stream.label, daily, [match.id]))
      } catch (err) {
        if (err instanceof ApiError) throw new ApiError(err.status, `${err.message} — matched TIDAL track ${match.id} "${match.title ?? '?'}" for "${track.artist} – ${track.title}"`)
        throw err
      }
      await recordAddedTrack(cacheKey, match.id)

      if (DEBUG) console.log(`[rawk-on/tidal] timing search=${Math.round(msSearch)}ms ensure=${Math.round(msEnsure)}ms add=${Math.round(msAdd)}ms`)
      return { ok: true, status: 'added', playlistId, playlistUrl: this.playlistUrl(playlistId), matched: track, matchedTitle: match.title, ms: Math.round(performance.now() - t0) }
    } catch (err) {
      return { ok: false, error: err instanceof Error ? err.message : String(err), needsAuth: err instanceof NeedsAuthError }
    }
  }

  async addHour(date: string, hourLabel: string, tracks: TrackInfo[], stream: StreamInfo): Promise<AddHourResult> {
    const t0 = performance.now()
    try {
      const cacheKey = `${this.id}·${stream.slug}·${date}·${hourLabel}` // provider- and stream-scoped
      const name = hourPlaylistName(stream.label, date, hourLabel)
      const daily = await this.ensurePlaylist(cacheKey, name, stream.label)
      const seen = new Set(daily.trackIds)

      const matches = await mapLimit(tracks, 2, async (tr) => ({ tr, id: (await this.searchTrackId(tr))?.id ?? null }))

      const notFound: string[] = []
      const toAdd: string[] = []
      let duplicates = 0
      for (const { tr, id } of matches) {
        if (!id) notFound.push(`${tr.artist} – ${tr.title}`)
        else if (seen.has(id)) duplicates++
        else { seen.add(id); toAdd.push(id) }
      }

      if (toAdd.length) {
        await this.addWithRecreate(cacheKey, name, stream.label, daily, toAdd)
        await recordAddedTracks(cacheKey, toAdd)
      }

      const ms = Math.round(performance.now() - t0)
      if (DEBUG) console.log(`[rawk-on/tidal] hour "${hourLabel}" — added ${toAdd.length}, dupes ${duplicates}, not found ${notFound.length}, ${ms}ms`)
      return { ok: true, playlistId: daily.id, playlistUrl: this.playlistUrl(daily.id), added: toAdd.length, duplicates, notFound, total: tracks.length, ms }
    } catch (err) {
      return { ok: false, error: err instanceof Error ? err.message : String(err), needsAuth: err instanceof NeedsAuthError }
    }
  }

  /**
   * Copy a playlist read off another service's page (Spotify, for now) to
   * TIDAL. TIDAL-only on purpose: it's the one write target that makes sense
   * for "Copy to TIDAL", whichever provider is active for The Current pages.
   *
   * First run: a NEW TIDAL playlist with the same name, in the same order.
   * Matches everything first and creates the playlist only if at least one
   * track matched, so a total miss doesn't leave an empty playlist behind.
   *
   * Later runs on the same source playlist sync instead (ADR 0003): read
   * what's on the TIDAL playlist now, and append only matched songs that
   * aren't there and weren't removed there after Rawk On added them. Nothing
   * is ever removed from TIDAL. If that TIDAL playlist was deleted, this
   * falls back to a fresh copy.
   */
  async copyPlaylist(
    name: string,
    sourceId: string,
    tracks: SourceTrack[],
    onProgress: (p: Extract<CopyPortMessage, { type: 'progress' }>) => void,
  ): Promise<CopyPlaylistResult> {
    const t0 = performance.now()
    try {
      if (!(await this.isConnected())) throw new NeedsAuthError('Not connected to TIDAL.')
      const total = tracks.length
      const linkKey = copyLinkKey('spotify', sourceId)

      // ── Copied before? Read what's on that TIDAL playlist now. ─────────────
      let link = await getCopyLink(linkKey)
      let onTidalNow: Set<string> | null = null
      let recreated = false
      if (link) {
        const ids = await this.playlistTrackIds(link.tidalId)
        if (ids === null) {
          if (DEBUG) console.log(`[rawk-on/tidal] copy "${name}" — TIDAL playlist ${link.tidalId} is gone, copying fresh`)
          await dropCopyLink(linkKey)
          link = null
          recreated = true
        } else {
          onTidalNow = new Set(ids)
        }
      }

      // ── Match (reusing earlier matches for rows seen before) ───────────────
      let done = 0
      onProgress({ type: 'progress', phase: 'matching', done, total })
      const known = link?.matches ?? {}
      const matches = await mapLimit(tracks, 2, async (tr) => {
        const key = copyRowKey(tr)
        let id: string | null = known[key] ?? null
        if (!id) {
          const want: TrackInfo = { ...tr, title: stripVersionSuffix(tr.title) }
          try {
            id = (await this.searchTrackId(want))?.id ?? null
          } catch (err) {
            // One bad search shouldn't sink a 300-track copy; auth errors still should.
            if (err instanceof NeedsAuthError) throw err
            if (DEBUG) console.warn('[rawk-on/tidal] copy search failed', tr, err)
          }
        }
        onProgress({ type: 'progress', phase: 'matching', done: ++done, total })
        return { tr, key, id }
      })

      const notFound: CopyMiss[] = []
      const ids: string[] = []
      // Rebuilt from this run's rows, so songs dropped from the source playlist
      // fall out of the cache.
      const matchMap: Record<string, string> = {}
      for (const { tr, key, id } of matches) {
        if (id) { ids.push(id); matchMap[key] = id }
        else notFound.push({ position: tr.position, title: tr.title, artist: tr.artist })
      }

      // ── Sync into the existing playlist ────────────────────────────────────
      if (link && onTidalNow) {
        const plan = planSync(ids, onTidalNow, new Set(link.addedIds))
        let current: CopyLink = { ...link, name, matches: matchMap, syncedAt: Date.now() }
        await setCopyLink(linkKey, current)
        if (plan.toAdd.length) {
          current = await this.appendRecorded(linkKey, current, plan.toAdd, onProgress)
        }
        const ms = Math.round(performance.now() - t0)
        if (DEBUG) console.log(`[rawk-on/tidal] sync "${name}" — added ${plan.toAdd.length}, already there ${plan.alreadyThere}, kept removed ${plan.keptRemoved}, not found ${notFound.length}, ${ms}ms`)
        return {
          ok: true, mode: 'synced', playlistId: current.tidalId, playlistUrl: this.playlistUrl(current.tidalId),
          added: plan.toAdd.length, total, notFound, alreadyThere: plan.alreadyThere, keptRemoved: plan.keptRemoved, recreated: false, ms,
        }
      }

      // ── First copy (or the old TIDAL playlist is gone) ─────────────────────
      if (!ids.length) {
        return { ok: true, mode: 'created', added: 0, total, notFound, alreadyThere: 0, keptRemoved: 0, recreated, ms: Math.round(performance.now() - t0) }
      }

      const playlistId = await this.createPlaylist(name, 'Spotify', 'Copied from Spotify with Rawk On.')
      // Link right away, so a copy that fails part way syncs into this
      // playlist on the next run instead of making a second one.
      const now = Date.now()
      let current: CopyLink = { tidalId: playlistId, name, addedIds: [], matches: matchMap, createdAt: now, syncedAt: now }
      await setCopyLink(linkKey, current)
      current = await this.appendRecorded(linkKey, current, ids, onProgress)

      const ms = Math.round(performance.now() - t0)
      if (DEBUG) console.log(`[rawk-on/tidal] copy "${name}" — added ${ids.length}/${total}, not found ${notFound.length}, ${ms}ms`)
      return {
        ok: true, mode: 'created', playlistId, playlistUrl: this.playlistUrl(playlistId),
        added: ids.length, total, notFound, alreadyThere: 0, keptRemoved: 0, recreated, ms,
      }
    } catch (err) {
      return { ok: false, error: err instanceof Error ? err.message : String(err), needsAuth: err instanceof NeedsAuthError }
    }
  }

  /** Append ids to a copied playlist in order, 100 at a time, recording each
   *  batch in the copy link as it lands. */
  private async appendRecorded(
    linkKey: string,
    link: CopyLink,
    ids: string[],
    onProgress: (p: Extract<CopyPortMessage, { type: 'progress' }>) => void,
  ): Promise<CopyLink> {
    const added = new Set(link.addedIds)
    onProgress({ type: 'progress', phase: 'adding', done: 0, total: ids.length })
    // addItems sends sequential 20-track chunks, so playlist order is kept.
    for (let i = 0; i < ids.length; i += 100) {
      const batch = ids.slice(i, i + 100)
      await this.addItems(link.tidalId, batch)
      for (const id of batch) added.add(id)
      link = { ...link, addedIds: [...added], syncedAt: Date.now() }
      await setCopyLink(linkKey, link)
      onProgress({ type: 'progress', phase: 'adding', done: Math.min(i + 100, ids.length), total: ids.length })
    }
    return link
  }

  async searchDebug(query: string): Promise<SearchDebugResult> {
    try {
      const doc = await this.api('/searchSuggestions', {
        query: { 'filter[query]': query.trim(), include: 'directHits,directHits.artists,directHits.albums' },
      })
      const data = Array.isArray(doc.data) ? doc.data[0] : doc.data
      const rel = data?.relationships?.directHits?.data
      const ranked = (Array.isArray(rel) ? rel : rel ? [rel] : []).filter((r) => r.type === 'tracks')
      const included = doc.included ?? []
      const trackById = new Map(included.filter((r) => r.type === 'tracks').map((r) => [r.id, r]))
      const nameById = new Map(included.filter((r) => r.type === 'artists').map((r) => [r.id, r.attributes?.name as string | undefined]))
      const albumById = new Map(included.filter((r) => r.type === 'albums').map((r) => [r.id, r.attributes?.title as string | undefined]))

      const top = ranked.slice(0, 15).map((r, i) => {
        const tr = trackById.get(r.id)
        const artists = relIds(tr?.relationships?.artists).map((id) => nameById.get(id)).filter(Boolean).join(', ')
        const album = relIds(tr?.relationships?.albums).map((id) => albumById.get(id)).filter(Boolean)[0]
        return { rank: i + 1, id: r.id, title: tr?.attributes?.title as string | undefined, artists: artists || undefined, album }
      })
      return { ok: true, query, count: ranked.length, top }
    } catch (err) {
      return { ok: false, error: err instanceof Error ? err.message : String(err) }
    }
  }
}
