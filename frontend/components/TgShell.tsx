"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import { haptic } from "@/lib/telegram";
import { IconHome, IconLayers, IconSearch, IconTarget } from "./Icons";
import TgProvider, { useTg } from "./TgProvider";

const TABS = [
  { href: "/tg", label: "Лента", icon: <IconHome /> },
  { href: "/tg/hujjatlar", label: "Хулосалар", icon: <IconLayers /> },
  { href: "/tg/savol", label: "Савол", icon: <IconSearch /> },
  { href: "/tg/sohalar", label: "Соҳалар", icon: <IconTarget /> },
];

function Frame({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const { webApp, ready, error } = useTg();
  const { user } = useAuth();
  const on = (href: string) => (href === "/tg" ? path === "/tg" : path.startsWith(href));

  return (
    <div className="tg-app">
      <header className="tg-head">
        <span className="brand-mark" aria-hidden>N</span>
        <div className="tg-title">
          <b>NormaMonitor</b>
          <small>{DEMO ? "Демо" : user?.full_name ? user.full_name : "Ҳуқуқий таҳлил. Бизнес учун."}</small>
        </div>
      </header>
      {ready && !webApp && !DEMO && !user && (
        <div className="notice info small tg-note">Илова Telegram ичида очилганда ҳисобингизга автоматик киради.</div>
      )}
      {error && <div className="notice error small tg-note">{error}</div>}
      <main className="tg-main">{children}</main>
      <nav className="tg-tabs" aria-label="Илова менюси">
        {TABS.map((t) => (
          <Link key={t.href} href={t.href} className={on(t.href) ? "on" : undefined} onClick={haptic}>
            {t.icon}
            <span>{t.label}</span>
          </Link>
        ))}
      </nav>
    </div>
  );
}

export default function TgShell({ children }: { children: React.ReactNode }) {
  return (
    <TgProvider>
      <Frame>{children}</Frame>
    </TgProvider>
  );
}
