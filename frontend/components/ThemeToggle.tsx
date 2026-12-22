"use client";

import { useEffect, useState } from "react";
import { IconMonitor, IconMoon, IconSun } from "./Icons";

type Mode = "system" | "light" | "dark";
const KEY = "nm_theme";
const NEXT: Record<Mode, Mode> = { system: "light", light: "dark", dark: "system" };
const LABEL: Record<Mode, string> = { system: "Тизим мавзуси", light: "Ёруғ мавзу", dark: "Қоронғи мавзу" };

/** Runs before the first paint (see app/layout.tsx) so the page never flashes. */
export const THEME_SCRIPT = `(function(){try{var t=localStorage.getItem("${KEY}");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t);}catch(e){}})();`;

function apply(mode: Mode) {
  const root = document.documentElement;
  if (mode === "system") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", mode);
  try {
    if (mode === "system") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, mode);
  } catch {
    /* private mode: the choice lasts for this page only */
  }
}

export default function ThemeToggle({ className = "iconbtn" }: { className?: string }) {
  const [mode, setMode] = useState<Mode>("system");

  useEffect(() => {
    try {
      const saved = localStorage.getItem(KEY);
      if (saved === "light" || saved === "dark") setMode(saved);
    } catch {
      /* ignore */
    }
  }, []);

  const next = NEXT[mode];
  return (
    <button
      type="button"
      className={className}
      onClick={() => {
        apply(next);
        setMode(next);
      }}
      title={`${LABEL[mode]} (босинг: ${LABEL[next].toLowerCase()})`}
      aria-label={`Мавзу: ${LABEL[mode]}. Ўзгартириш`}
    >
      {mode === "light" ? <IconSun /> : mode === "dark" ? <IconMoon /> : <IconMonitor />}
    </button>
  );
}
