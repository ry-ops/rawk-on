import { COPY_PORT, type CopyPortRequest, type CopyPortMessage } from '../shared/types.ts'
import type { Message, AddTrackResult, AddHourResult, AuthResult, RedirectUriResult, SearchDebugResult, ClearCacheResult, CopyLinkResult } from '../shared/types.ts'
import { getSettings } from '../shared/settings.ts'
import { TidalProvider } from './tidal-provider.ts'
import { SpotifyProvider } from './spotify-provider.ts'
import { clearDaily, purgeLegacyDaily, getCopyLink, copyLinkKey } from './storage.ts'
import type { MusicProvider } from './provider.ts'

type Response = AddTrackResult | AddHourResult | AuthResult | RedirectUriResult | SearchDebugResult | ClearCacheResult | CopyLinkResult

const tidal = new TidalProvider()

const providers: Record<string, MusicProvider> = {
  tidal,
  spotify: new SpotifyProvider(),
}

// On load, drop any pre-provider-scoping cache entries so a stale id from one
// service can never be reused by the other.
void purgeLegacyDaily(Object.keys(providers)).then((n) => {
  if (n) console.log(`[rawk-on] purged ${n} legacy playlist-cache entr${n === 1 ? 'y' : 'ies'}`)
})

async function getProvider(): Promise<MusicProvider> {
  const { provider } = await getSettings()
  return providers[provider] ?? providers.tidal
}

async function handle(msg: Message): Promise<Response> {
  switch (msg.type) {
    case 'ADD_TRACK': {
      const p = await getProvider()
      return p.addTrack(msg.track, msg.stream)
    }

    case 'GET_AUTH_STATE': {
      const p = await getProvider()
      return { ok: true, state: { connected: await p.isConnected(), provider: p.id } }
    }

    case 'LOGIN': {
      const p = await getProvider()
      try {
        await p.login()
        return { ok: true, state: { connected: true, provider: p.id } }
      } catch (err) {
        return { ok: false, error: err instanceof Error ? err.message : String(err) }
      }
    }

    case 'LOGOUT': {
      const p = await getProvider()
      await p.logout()
      return { ok: true, state: { connected: false, provider: p.id } }
    }

    case 'GET_REDIRECT_URI': {
      const p = await getProvider()
      return { redirectUri: p.redirectUri() }
    }

    case 'SEARCH_DEBUG': {
      const p = await getProvider()
      return p.searchDebug(msg.query)
    }

    case 'ADD_HOUR': {
      const p = await getProvider()
      return p.addHour(msg.date, msg.hourLabel, msg.tracks, msg.stream)
    }

    case 'CLEAR_CACHE': {
      const removed = await clearDaily(msg.provider)
      return { ok: true, removed }
    }

    case 'GET_COPY_LINK': {
      // Lets the Spotify page label its button "Sync to TIDAL" for a playlist
      // that was copied before. Local lookup only; no TIDAL call.
      const link = await getCopyLink(copyLinkKey(msg.source, msg.sourceId))
      return link ? { linked: true, playlistUrl: tidal.playlistUrl(link.tidalId) } : { linked: false }
    }
  }
}

chrome.runtime.onMessage.addListener((msg: Message, _sender, sendResponse) => {
  handle(msg).then(sendResponse, (err: unknown) => {
    console.error('[rawk-on] handler error', err)
    sendResponse({ ok: false, error: err instanceof Error ? err.message : String(err) })
  })
  return true
})

// "Copy to TIDAL" from a Spotify playlist page. A port rather than one
// sendMessage so progress can stream back while a long playlist is matched;
// port traffic also keeps the MV3 worker awake for the length of the copy.
chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== COPY_PORT) return
  let open = true
  port.onDisconnect.addListener(() => { open = false })
  const post = (msg: CopyPortMessage): void => {
    if (open) port.postMessage(msg)
  }
  port.onMessage.addListener((req: CopyPortRequest) => {
    if (req?.type !== 'COPY_PLAYLIST') return
    void tidal
      .copyPlaylist(req.name, req.sourceId, req.tracks, post)
      .then((result) => post({ type: 'result', result }))
  })
})

// Diagnostic: run `await rawkSearch('Death Cab for Cutie Riptides')` from the
// service-worker console — uses whichever provider is currently active.
;(globalThis as unknown as { rawkSearch: (q: string) => Promise<SearchDebugResult> }).rawkSearch =
  async (q: string) => (await getProvider()).searchDebug(q)
