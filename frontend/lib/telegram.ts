// Telegram Mini App SDK (https://core.telegram.org/bots/webapps), loaded on demand.

export interface TgWebApp {
  initData: string;
  initDataUnsafe: { start_param?: string; user?: { id: number; first_name?: string } };
  colorScheme: "light" | "dark";
  platform: string;
  version: string;
  ready(): void;
  expand(): void;
  isVersionAtLeast(v: string): boolean;
  setHeaderColor(color: string): void;
  setBackgroundColor(color: string): void;
  setBottomBarColor?(color: string): void;
  onEvent(event: string, cb: () => void): void;
  offEvent(event: string, cb: () => void): void;
  openLink(url: string): void;
  BackButton: { show(): void; hide(): void; onClick(cb: () => void): void; offClick(cb: () => void): void };
  HapticFeedback?: { impactOccurred(style: "light" | "medium"): void; selectionChanged(): void };
}

declare global {
  interface Window {
    Telegram?: { WebApp?: TgWebApp };
  }
}

const SDK = "https://telegram.org/js/telegram-web-app.js";
let loading: Promise<TgWebApp | null> | null = null;

/** Resolves to the WebApp object inside Telegram, or null in an ordinary browser. */
export function loadTelegram(): Promise<TgWebApp | null> {
  if (typeof window === "undefined") return Promise.resolve(null);
  loading ??= new Promise((resolve) => {
    const done = () => {
      const wa = window.Telegram?.WebApp;
      resolve(wa && wa.initData ? wa : null);
    };
    if (window.Telegram?.WebApp) return done();
    const s = document.createElement("script");
    s.src = SDK;
    s.async = true;
    s.onload = done;
    s.onerror = () => resolve(null);
    document.head.appendChild(s);
    setTimeout(done, 4000); // SDK blocked or slow: continue as a normal web page
  });
  return loading;
}

export function haptic() {
  try {
    window.Telegram?.WebApp?.HapticFeedback?.selectionChanged();
  } catch {
    /* not in Telegram */
  }
}

/** Open an external link: in Telegram via its in-app browser. */
export function openExternal(url: string) {
  const wa = window.Telegram?.WebApp;
  if (wa?.initData) wa.openLink(url);
  else window.open(url, "_blank", "noopener");
}
