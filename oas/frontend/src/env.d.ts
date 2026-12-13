/// <reference types="vite/client" />

interface PyWebViewApi {
  quit_app: () => Promise<boolean>
  hide_to_tray: () => Promise<boolean>
  open_external: (url: string) => Promise<boolean>
}

interface Window {
  pywebview?: {
    api?: PyWebViewApi
  }
}
