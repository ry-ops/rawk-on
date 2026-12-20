// Hover "Save" pill (The Current logo + label) and toast notifications.
// Styled to echo the site's own save control: icon + word, flex row, rounded.

// Button icon — "metal hand" 🤘 (Noun Project icon #1200426; CC BY, attribution
// required). Black line art on transparent, inlined as a data: URI so it works
// inside the content script with no web_accessible_resources plumbing. It's
// inverted to white in CSS to read on the dark pill. Swap this import + the
// .tp-logo filter to change the icon.
import logoUrl from '../assets/metal-hand.png?inline'

const STYLE_ID = 'tidal-pool-styles'

const CSS = `
.tp-row { position: relative; }
.tp-add-btn {
  position: absolute;
  top: 8px;
  right: 8px;                 /* top-right corner of the song card */
  display: inline-flex;
  align-items: center;
  gap: 8px;                   /* like the site's save control (gap: .5rem) */
  padding: 7px 15px 7px 8px;
  font: 600 15px/1 system-ui, sans-serif;
  color: #fff;
  background: rgba(17,17,17,.92);
  border: 1px solid rgba(255,255,255,.22);
  border-radius: 999px;
  box-shadow: 0 1px 5px rgba(0,0,0,.35);
  cursor: pointer;
  opacity: 0;
  transition: opacity .12s ease, transform .12s ease, background .12s ease;
  z-index: 5;
}
.tp-logo {
  width: 28px;
  height: 28px;
  display: block;
  flex: 0 0 auto;
  filter: invert(1);          /* black line art → white on the dark pill */
}
.tp-label { white-space: nowrap; }
.tp-row:hover .tp-add-btn,
.tp-add-btn:focus-visible { opacity: 1; }
.tp-add-btn:hover { transform: scale(1.05); }
.tp-add-btn[disabled] { cursor: default; }
.tp-add-btn.tp-done { background: #da291c; border-color: #da291c; }
.tp-add-btn.tp-dupe { background: #555; border-color: #555; }
.tp-add-btn.tp-err  { background: #7a1410; border-color: #a6271d; }

/* Inline "Add hour" pill in each hour header — always visible. */
.tp-hour-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-left: 14px;
  padding: 6px 14px 6px 7px;
  font: 600 14px/1 system-ui, sans-serif;
  color: #fff;
  background: rgba(17,17,17,.92);
  border: 1px solid rgba(255,255,255,.22);
  border-radius: 999px;
  box-shadow: 0 1px 5px rgba(0,0,0,.3);
  cursor: pointer;
  vertical-align: middle;
  transition: filter .12s ease, background .12s ease;
}
.tp-hour-btn:hover { filter: brightness(1.12); }
.tp-hour-btn[disabled] { cursor: default; }
.tp-hour-btn .tp-logo { width: 24px; height: 24px; }
.tp-hour-btn .tp-spin { width: 24px; height: 24px; }
.tp-hour-btn.tp-done { background: #da291c; border-color: #da291c; }
.tp-hour-btn.tp-err  { background: #7a1410; border-color: #a6271d; }

@keyframes tp-spin { to { transform: rotate(360deg); } }
.tp-spin {
  width: 28px; height: 28px;
  border: 2px solid rgba(255,255,255,.35);
  border-top-color: #fff;
  border-radius: 50%;
  box-sizing: border-box;
  animation: tp-spin .7s linear infinite;
  flex: 0 0 auto;
}

.tp-toast-wrap {
  position: fixed;
  bottom: 20px;
  right: 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  z-index: 2147483647;
}
.tp-toast {
  min-width: 220px;
  max-width: 360px;
  padding: 12px 14px;
  font: 500 13px/1.4 system-ui, sans-serif;
  color: #fff;
  background: #111;
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(0,0,0,.3);
  opacity: 0;
  transform: translateY(8px);
  transition: opacity .18s ease, transform .18s ease;
}
.tp-toast.tp-show { opacity: 1; transform: translateY(0); }
.tp-toast.tp-ok   { background: #da291c; }
.tp-toast.tp-info { background: #333; }
.tp-toast.tp-bad  { background: #7a1410; }
.tp-toast a { color: #fff; text-decoration: underline; }

/* "Copy to TIDAL" on Spotify playlist pages. Sits in the action bar; floats
   top-right when the action bar can't be found. */
.tp-copy-btn { margin-left: 16px; }
.tp-copy-btn.tp-float {
  position: fixed;
  top: 72px;
  right: 24px;
  margin: 0;
  z-index: 2147483646;
}

/* Result card after a copy: summary, open link, and the songs that missed. */
.tp-panel {
  position: fixed;
  top: 72px;
  right: 24px;
  width: 360px;
  max-height: calc(100vh - 140px);
  display: flex;
  flex-direction: column;
  font: 500 13px/1.45 system-ui, sans-serif;
  color: #fff;
  background: #111;
  border: 1px solid rgba(255,255,255,.18);
  border-radius: 12px;
  box-shadow: 0 12px 32px rgba(0,0,0,.45);
  z-index: 2147483647;
}
.tp-panel-head { padding: 14px 16px 10px; border-bottom: 1px solid rgba(255,255,255,.12); }
.tp-panel-head strong { font-size: 15px; }
.tp-panel-head a { color: #fff; }
.tp-panel-sub { color: rgba(255,255,255,.7); margin-top: 4px; }
.tp-panel-list {
  margin: 0;
  padding: 8px 16px 8px 40px;
  overflow-y: auto;
  color: rgba(255,255,255,.88);
}
.tp-panel-list li { margin: 2px 0; }
.tp-panel-foot {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  padding: 10px 16px 14px;
  border-top: 1px solid rgba(255,255,255,.12);
}
.tp-panel-foot button {
  font: 600 13px/1 system-ui, sans-serif;
  color: #fff;
  background: #333;
  border: 1px solid rgba(255,255,255,.2);
  border-radius: 999px;
  padding: 8px 14px;
  cursor: pointer;
}
.tp-panel-foot button:hover { filter: brightness(1.15); }
`

const logoImg = `<img class="tp-logo" src="${logoUrl}" alt="" />`

// Active service label, kept in sync from settings by the content script so pill
// captions read "TIDAL" or "Spotify" — matching where songs actually land.
const SERVICE_LABELS: Record<string, string> = { tidal: 'TIDAL', spotify: 'Spotify' }
let serviceLabel = 'your playlist'

export function getServiceLabel(): string {
  return serviceLabel
}

export function setServiceLabel(provider: string): void {
  const next = SERVICE_LABELS[provider]
  if (!next || next === serviceLabel) return
  serviceLabel = next
  // Refresh captions on idle buttons already wired into the page.
  document.querySelectorAll<HTMLButtonElement>('.tp-add-btn').forEach((b) => {
    if (!/tp-done|tp-dupe|tp-err/.test(b.className)) {
      b.title = `Add to today’s ${serviceLabel} playlist`
      b.setAttribute('aria-label', `Add to ${serviceLabel}`)
    }
  })
  document.querySelectorAll<HTMLButtonElement>('.tp-hour-btn').forEach((b) => {
    if (!/tp-done|tp-err/.test(b.className)) {
      b.title = `Add this hour’s songs to a new ${serviceLabel} playlist`
    }
  })
}

export function pill(label: string, opts: { spinner?: boolean } = {}): string {
  const icon = opts.spinner ? '<span class="tp-spin"></span>' : logoImg
  return `${icon}<span class="tp-label">${label}</span>`
}

export function injectStyles(): void {
  if (document.getElementById(STYLE_ID)) return
  const style = document.createElement('style')
  style.id = STYLE_ID
  style.textContent = CSS
  document.documentElement.appendChild(style)
}

export function createAddButton(
  onClick: (btn: HTMLButtonElement) => void,
): HTMLButtonElement {
  const btn = document.createElement('button')
  btn.className = 'tp-add-btn'
  btn.type = 'button'
  btn.title = `Add to today’s ${serviceLabel} playlist`
  btn.setAttribute('aria-label', `Add to ${serviceLabel}`)
  btn.innerHTML = pill('Add')
  btn.addEventListener('click', (e) => {
    e.preventDefault()
    e.stopPropagation()
    onClick(btn)
  })
  return btn
}

export function setButtonState(
  btn: HTMLButtonElement,
  state: 'idle' | 'loading' | 'done' | 'dupe' | 'error',
): void {
  btn.classList.remove('tp-done', 'tp-dupe', 'tp-err')
  btn.disabled = state === 'loading'
  switch (state) {
    case 'loading':
      btn.innerHTML = pill('Adding…', { spinner: true })
      btn.title = 'Adding…'
      break
    case 'done':
      btn.classList.add('tp-done')
      btn.innerHTML = pill('Added ✓')
      btn.title = `Added to ${serviceLabel}`
      break
    case 'dupe':
      btn.classList.add('tp-dupe')
      btn.innerHTML = pill('Already')
      btn.title = 'Already in today’s playlist'
      break
    case 'error':
      btn.classList.add('tp-err')
      btn.innerHTML = pill('Retry')
      btn.title = 'Failed — click to retry'
      break
    default:
      btn.innerHTML = pill('Add')
      btn.title = `Add to today’s ${serviceLabel} playlist`
  }
}

// ── "Add hour" pill ───────────────────────────────────────────────────────────

export function createHourButton(
  onClick: (btn: HTMLButtonElement) => void,
): HTMLButtonElement {
  const btn = document.createElement('button')
  btn.className = 'tp-hour-btn'
  btn.type = 'button'
  btn.title = `Add this hour’s songs to a new ${serviceLabel} playlist`
  btn.innerHTML = pill('Add hour')
  btn.addEventListener('click', (e) => {
    e.preventDefault()
    e.stopPropagation()
    onClick(btn)
  })
  return btn
}

export function setHourButtonState(
  btn: HTMLButtonElement,
  state: 'idle' | 'loading' | 'done' | 'error',
  label?: string,
): void {
  btn.classList.remove('tp-done', 'tp-err')
  btn.disabled = state === 'loading'
  switch (state) {
    case 'loading':
      btn.innerHTML = pill(label ?? 'Adding…', { spinner: true })
      break
    case 'done':
      btn.classList.add('tp-done')
      btn.innerHTML = pill(label ?? 'Done ✓')
      break
    case 'error':
      btn.classList.add('tp-err')
      btn.innerHTML = pill(label ?? 'Retry')
      break
    default:
      btn.innerHTML = pill('Add hour')
  }
}

let wrap: HTMLElement | null = null
function toastWrap(): HTMLElement {
  if (wrap && document.body.contains(wrap)) return wrap
  wrap = document.createElement('div')
  wrap.className = 'tp-toast-wrap'
  document.body.appendChild(wrap)
  return wrap
}

/**
 * One piece of a toast: plain text, bold text, or a link. Song titles and
 * error messages come from the page and the network, so a toast is built
 * from text nodes and never parsed as HTML.
 */
export type ToastPart = string | { strong: string } | { link: string; text: string }

function toastNode(part: ToastPart): Node {
  if (typeof part === 'string') return document.createTextNode(part)
  if ('strong' in part) {
    const b = document.createElement('strong')
    b.textContent = part.strong
    return b
  }
  // Only web links: a javascript: or data: URL shows as its text instead.
  if (!/^https?:\/\//i.test(part.link)) return document.createTextNode(part.text)
  const a = document.createElement('a')
  a.href = part.link
  a.target = '_blank'
  a.rel = 'noopener noreferrer'
  a.textContent = part.text
  return a
}

export function toast(
  message: string | ToastPart[],
  kind: 'ok' | 'info' | 'bad' = 'ok',
  ms = 3500,
): void {
  const el = document.createElement('div')
  el.className = `tp-toast tp-${kind}`
  for (const part of typeof message === 'string' ? [message] : message) el.appendChild(toastNode(part))
  toastWrap().appendChild(el)
  requestAnimationFrame(() => el.classList.add('tp-show'))
  setTimeout(() => {
    el.classList.remove('tp-show')
    setTimeout(() => el.remove(), 220)
  }, ms)
}
