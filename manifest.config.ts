import { defineManifest } from '@crxjs/vite-plugin'

export default defineManifest({
  manifest_version: 3,
  // Pinned public key → permanent extension ID (cdimphoionaangeagpenibioamgmbbfd),
  // independent of folder path or machine. Redirect URI therefore stays constant:
  //   https://cdimphoionaangeagpenibioamgmbbfd.chromiumapp.org/
  // The matching private key is in extension-private-key.pem (gitignored — keep it
  // safe; it's only needed to self-pack a .crx, not to load unpacked or publish to CWS).
  key: 'MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAjxFVmrB7NFKOTEkCktLmJ6atRbQdKjbgFU2DqvnyynySHpfbxyMlK6U11fwxMPF+RLULDYfGu0fiSLNoaQWxDI1IDDnkYcAs/KgZrL1Gkv4N868KPiQmZtS9MPdt0bgpopvt257JKZSMPN+uwduRD7+M0d4Qe/aMlql3BSQuoD4jHFE8DsndEH4j6it2+nBxYpfWymbG9z5QXpKzGnP8jOLxI3vN9M7YR5o479pL31OK0Rm/3e8RQyBo8MuDhLzhIGEJv8y4T+5YzEoi0bcbfrDulKDcV4URz85/bGOUNq6rrf92ZD1a2b9m+kGZ4byZ3k0CZS+7dUMHXwDW8KDN6QIDAQAB',
  name: 'Rawk On',
  version: '1.2.0',
  description:
    'Add songs from The Current’s streams to a daily TIDAL or Spotify playlist, and copy Spotify playlists to TIDAL.',
  icons: {
    16: 'icons/icon-16.png',
    32: 'icons/icon-32.png',
    48: 'icons/icon-48.png',
    128: 'icons/icon-128.png',
  },
  action: {
    default_popup: 'src/popup/index.html',
    default_title: 'Rawk On',
    default_icon: {
      16: 'icons/icon-16.png',
      32: 'icons/icon-32.png',
      48: 'icons/icon-48.png',
    },
  },
  options_ui: {
    page: 'src/options/index.html',
    open_in_tab: true,
  },
  background: {
    service_worker: 'src/background/service-worker.ts',
    type: 'module',
  },
  content_scripts: [
    {
      matches: [
        'https://www.thecurrent.org/playlist/*',
        'https://www.carbonsound.fm/playlist*',
      ],
      js: ['src/content/main.ts'],
      run_at: 'document_idle',
    },
    {
      // "Copy to TIDAL" on Spotify playlist pages. Matches the whole web player
      // because it routes client-side: you can land on /home and click through
      // to a playlist without a page load. The script stays idle off /playlist/.
      matches: ['https://open.spotify.com/*'],
      js: ['src/content/spotify.ts'],
      run_at: 'document_idle',
    },
  ],
  permissions: ['storage', 'identity', 'webNavigation'],
  host_permissions: [
    'https://www.thecurrent.org/*',
    'https://www.carbonsound.fm/*',
    'https://openapi.tidal.com/*',
    'https://auth.tidal.com/*',
    'https://login.tidal.com/*',
    'https://api.spotify.com/*',
    'https://accounts.spotify.com/*',
  ],
})
