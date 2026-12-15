// "Copy to TIDAL" on open.spotify.com playlist pages.
//
// The first click copies the playlist to a new TIDAL playlist. After that the
// button reads "Sync to TIDAL" and a click adds only the songs that are new
// since last time (ADR 0003).
//
// Reads the playlist the user is viewing straight off the page (see
// spotify-extract.ts), hands the track list to the service worker over a port,
// and shows progress on the pill plus a result card listing what didn't match.
// The TIDAL side (login, search, matching, playlist writes) is the same code
// the Add buttons on The Current use.

import {
  COPY_PORT,
  type CopyPortMessage,
  type CopyPortRequest,
  type CopyPlaylistResult,
  type CopyLinkResult,
  type SourceTrack,
} from '../shared/types.ts'
import { injectStyles, pill, toast } from './ui.ts'
import { pick, pickAll } from './selectors.ts'
import { SPOTIFY_SELECTORS as S } from './spotify-selectors.ts'
import {
  playlistIdFromUrl,
  playlistName,
  findTracklist,
  expectedCount,
  readRow,
  readAllTracks,
} from './spotify-extract.ts'

const BTN_ID = 'rawk-copy-to-tidal'
const PANEL_ID = 'rawk-copy-panel'

let busy = false
/** Spotify playlist id whose copy link was last looked up, and the answer. */
let linkFor: string | null = null
let linked = false

function contextInvalidated(): boolean {
  return !chrome.runtime?.id
}

// ── Button ───────────────────────────────────────────────────────────────────

function setLabel(btn: HTMLButtonElement, label: string, opts: { spinner?: boolean; state?: 'done' | 'error' } = {}): void {
  btn.classList.remove('tp-done', 'tp-err')
  if (opts.state === 'done') btn.classList.add('tp-done')
  if (opts.state === 'error') btn.classList.add('tp-err')
  btn.innerHTML = pill(label, { spinner: opts.spinner })
}

function idleLabel(btn: HTMLButtonElement): void {
  setLabel(btn, linked ? 'Sync to TIDAL' : 'Copy to TIDAL')
  btn.title = linked
    ? 'Add songs that are new since the last copy to the same TIDAL playlist'
    : 'Copy this playlist to a new TIDAL playlist'
}

/** Ask the worker (local storage only) whether this playlist was copied
 *  before, so the button can say Sync instead of Copy. */
function checkLink(btn: HTMLButtonElement, id: string): void {
  if (linkFor === id || contextInvalidated()) return
  linkFor = id
  linked = false
  idleLabel(btn)
  chrome.runtime
    .sendMessage({ type: 'GET_COPY_LINK', source: 'spotify', sourceId: id })
    .then((res: CopyLinkResult | undefined) => {
      if (linkFor !== id || busy) return
      linked = Boolean(res?.linked)
      idleLabel(btn)
    })
    .catch(() => { /* worker asleep or reloading: stay on "Copy" */ })
}

function createCopyButton(): HTMLButtonElement {
  const btn = document.createElement('button')
  btn.id = BTN_ID
  btn.type = 'button'
  btn.className = 'tp-hour-btn tp-copy-btn'
  idleLabel(btn)
  btn.addEventListener('click', (e) => {
    e.preventDefault()
    e.stopPropagation()
    void handleCopy(btn)
  })
  return btn
}

/** Keep exactly one button on playlist pages, none elsewhere. Spotify is a
 *  single-page app, so this runs on every DOM change, cheaply. */
function placeButton(): void {
  const id = playlistIdFromUrl()
  const onPlaylist = id !== null && findTracklist() !== null
  let btn = document.getElementById(BTN_ID) as HTMLButtonElement | null

  if (!onPlaylist) {
    if (btn && !busy) btn.remove()
    return
  }
  if (!btn) {
    linkFor = null // fresh button: look the playlist up again
    btn = createCopyButton()
  }
  if (!busy && id) checkLink(btn, id)

  const bar = pick(document, S.actionBar)
  if (bar) {
    if (btn.parentElement !== bar) {
      btn.classList.remove('tp-float')
      bar.appendChild(btn)
    }
  } else if (btn.parentElement !== document.body) {
    btn.classList.add('tp-float')
    document.body.appendChild(btn)
  }
}

// ── Copy ─────────────────────────────────────────────────────────────────────

async function handleCopy(btn: HTMLButtonElement): Promise<void> {
  if (busy) return
  if (contextInvalidated()) {
    setLabel(btn, 'Reload page', { state: 'error' })
    toast('Rawk On was updated — reload this page.', 'bad', 6000)
    return
  }

  const id = playlistIdFromUrl()
  if (!id) return
  const name = playlistName()

  busy = true
  btn.disabled = true
  document.getElementById(PANEL_ID)?.remove()
  try {
    setLabel(btn, 'Reading songs…', { spinner: true })
    const { tracks, expected, unreadable } = await readAllTracks(
      ({ read, expected: exp }) => setLabel(btn, `Reading ${read}${exp ? `/${exp}` : ''}…`, { spinner: true }),
      () => playlistIdFromUrl() === id,
    )
    if (!tracks.length) {
      setLabel(btn, 'Retry', { state: 'error' })
      toast('Couldn’t read any songs from this playlist. Run __rawkSpotifySelfTest() in the console to check selectors.', 'bad', 7000)
      return
    }

    const result = await sendCopy({ type: 'COPY_PLAYLIST', source: 'spotify', sourceId: id, name, tracks }, btn)
    if (result.ok && result.playlistId && playlistIdFromUrl() === id) { linkFor = id; linked = true }
    renderResult(btn, name, result, { expected, unreadable, read: tracks.length })
  } catch (err) {
    setLabel(btn, 'Retry', { state: 'error' })
    const msg = err instanceof Error ? err.message : String(err)
    toast(
      /context invalidated|Extension context/i.test(msg)
        ? 'Rawk On was updated — reload this page.'
        : `Couldn’t copy: ${escapeHtml(msg)}`,
      'bad',
      6000,
    )
  } finally {
    busy = false
    btn.disabled = false
  }
}

function sendCopy(req: CopyPortRequest, btn: HTMLButtonElement): Promise<CopyPlaylistResult> {
  return new Promise((resolve, reject) => {
    const port = chrome.runtime.connect({ name: COPY_PORT })
    let settled = false
    port.onMessage.addListener((msg: CopyPortMessage) => {
      if (msg.type === 'progress') {
        const verb = msg.phase === 'matching' ? 'Matching' : 'Adding'
        setLabel(btn, `${verb} ${msg.done}/${msg.total}…`, { spinner: true })
      } else if (msg.type === 'result') {
        settled = true
        port.disconnect()
        resolve(msg.result)
      }
    })
    port.onDisconnect.addListener(() => {
      if (!settled) reject(new Error(chrome.runtime.lastError?.message ?? 'Lost the connection to Rawk On.'))
    })
    port.postMessage(req)
  })
}

// ── Result card ──────────────────────────────────────────────────────────────

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag)
  if (cls) e.className = cls
  if (text !== undefined) e.textContent = text
  return e
}

function renderResult(
  btn: HTMLButtonElement,
  name: string,
  res: CopyPlaylistResult,
  read: { expected: number | null; unreadable: number[]; read: number },
): void {
  if (!res.ok) {
    setLabel(btn, 'Retry', { state: 'error' })
    toast(
      res.needsAuth
        ? 'Not connected to TIDAL. Open Rawk On’s settings, choose TIDAL and log in, then try again.'
        : `Couldn’t copy: ${escapeHtml(res.error)}`,
      'bad',
      7000,
    )
    return
  }

  const synced = res.mode === 'synced'
  if (synced) setLabel(btn, res.added ? `Added ${res.added} new` : 'Up to date', { state: 'done' })
  else setLabel(btn, res.added ? `Copied ${res.added}/${res.total}` : 'No matches', { state: res.added ? 'done' : 'error' })

  const panel = el('div', 'tp-panel')
  panel.id = PANEL_ID
  panel.setAttribute('role', 'dialog')
  panel.setAttribute('aria-label', 'Copy to TIDAL result')

  const head = el('div', 'tp-panel-head')
  if (res.playlistUrl) {
    const strong = el('strong')
    const a = el('a', undefined, name)
    a.href = res.playlistUrl
    a.target = '_blank'
    a.rel = 'noopener'
    if (synced && res.added) strong.append(`Added ${res.added} new song${res.added === 1 ? '' : 's'} to `, a)
    else if (synced) strong.append(a, ' on TIDAL is up to date')
    else strong.append(`${res.added} of ${res.total} songs copied to `, a)
    head.append(strong)
  } else {
    head.append(el('strong', undefined, `None of the ${res.total} songs matched on TIDAL, so I didn’t create a playlist.`))
  }

  const notes: string[] = []
  if (res.recreated) notes.push('the TIDAL playlist from last time was gone, so I made a new one')
  if (synced && res.alreadyThere) notes.push(`${res.alreadyThere} already there`)
  if (res.keptRemoved) notes.push(`${res.keptRemoved} you removed on TIDAL, left out`)
  if (res.notFound.length) notes.push(`${res.notFound.length} not found on TIDAL`)
  if (read.unreadable.length) notes.push(`${read.unreadable.length} skipped (podcast episodes or local files)`)
  if (read.expected !== null && read.read + read.unreadable.length < read.expected) {
    notes.push(`only ${read.read + read.unreadable.length} of ${read.expected} rows loaded`)
  }
  notes.push(`${(res.ms / 1000).toFixed(1)}s`)
  head.append(el('div', 'tp-panel-sub', notes.join(' · ')))
  panel.append(head)

  const missLines = res.notFound.map((m) => `${m.artist} – ${m.title}`)
  if (missLines.length) {
    const list = el('ol', 'tp-panel-list')
    for (const m of res.notFound) {
      const li = el('li', undefined, `${m.artist} – ${m.title}`)
      li.value = m.position
      list.append(li)
    }
    panel.append(list)
  }

  const foot = el('div', 'tp-panel-foot')
  if (missLines.length) {
    const copy = el('button', undefined, 'Copy missing list')
    copy.type = 'button'
    copy.addEventListener('click', () => {
      void navigator.clipboard.writeText(missLines.join('\n')).then(
        () => { copy.textContent = 'Copied ✓' },
        () => { copy.textContent = 'Couldn’t copy' },
      )
    })
    foot.append(copy)
  }
  const close = el('button', undefined, 'Close')
  close.type = 'button'
  close.addEventListener('click', () => panel.remove())
  foot.append(close)
  panel.append(foot)

  document.body.append(panel)
  if (res.notFound.length) console.log(`[rawk-on] "${name}" not found on TIDAL:`, res.notFound)
}

// ── Console helper ───────────────────────────────────────────────────────────

/** __rawkSpotifySelfTest() — check the selectors against the live page
 *  without scrolling or touching TIDAL. */
function selfTest(): void {
  const list = findTracklist()
  console.log('[rawk-on] playlist id:', playlistIdFromUrl(), '· name:', playlistName())
  if (!list) {
    console.log('[rawk-on] No track list found. Edit src/content/spotify-selectors.ts → tracklist.')
    return
  }
  console.log('[rawk-on] expected tracks (aria-rowcount − 1):', expectedCount(list))
  const rows = pickAll(list, S.row)
  console.log(`[rawk-on] rows in DOM right now: ${rows.length}`)
  const sample: (Omit<SourceTrack, 'position'> | null)[] = rows.slice(0, 8).map(readRow)
  console.table(sample)
}

// ── Start ────────────────────────────────────────────────────────────────────

function start(): void {
  injectStyles()
  placeButton()
  let queued = false
  const observer = new MutationObserver(() => {
    if (queued) return
    queued = true
    requestAnimationFrame(() => {
      queued = false
      placeButton()
    })
  })
  observer.observe(document.body, { childList: true, subtree: true })
  ;(window as unknown as { __rawkSpotifySelfTest: () => void }).__rawkSpotifySelfTest = selfTest
}

if (document.body) start()
else document.addEventListener('DOMContentLoaded', start)
