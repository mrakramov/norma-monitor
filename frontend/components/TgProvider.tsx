"use client";

import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { post, setToken } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import { loadTelegram, type TgWebApp } from "@/lib/telegram";
import type { User } from "@/lib/types";

interface TgState {
  webApp: TgWebApp | null;
  ready: boolean; // SDK checked and (if possible) signed in
  error: string;
}
const TgContext = createContext<TgState>({ webApp: null, ready: false, error: "" });
export const useTg = () => useContext(TgContext);

function syncTheme(wa: TgWebApp) {
  document.documentElement.setAttribute("data-theme", wa.colorScheme === "dark" ? "dark" : "light");
  // Read the token, not body's computed colour: the body animates between themes.
  const hex = getComputedStyle(document.documentElement).getPropertyValue("--bg").trim();
  if (hex && wa.isVersionAtLeast("6.1")) {
    wa.setHeaderColor(hex);
    wa.setBackgroundColor(hex);
    wa.setBottomBarColor?.(hex);
  }
}

/**
 * Inside Telegram: signs in with initData (one account per Telegram user),
 * follows Telegram's light/dark theme and opens a deep link (start_param
 * "doc_12" -> that document). In a normal browser the app still works with
 * public data, which makes testing on a computer easy.
 */
export default function TgProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<TgState>({ webApp: null, ready: false, error: "" });
  const { setUser } = useAuth();
  const router = useRouter();
  const path = usePathname();

  useEffect(() => {
    let off: (() => void) | undefined;
    loadTelegram().then(async (wa) => {
      if (!wa) return setState({ webApp: null, ready: true, error: "" });
      wa.ready();
      wa.expand();
      const onTheme = () => syncTheme(wa);
      onTheme();
      wa.onEvent("themeChanged", onTheme);
      off = () => wa.offEvent("themeChanged", onTheme);

      let error = "";
      let start = wa.initDataUnsafe.start_param || "";
      if (!DEMO) {
        try {
          const r = await post<{ access_token: string; user: User; start_param: string }>("/auth/telegram", { init_data: wa.initData });
          setToken(r.access_token);
          setUser(r.user);
          start = r.start_param || start;
        } catch (e) {
          error = (e as Error).message;
        }
      }
      setState({ webApp: wa, ready: true, error });
      const m = start.match(/^doc_(\d+)$/);
      if (m && path === "/tg") router.replace(`/tg/hujjat?id=${m[1]}`);
    });
    return () => off?.();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <TgContext.Provider value={state}>{children}</TgContext.Provider>;
}
