"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import Brand from "./Brand";
import ThemeToggle from "./ThemeToggle";

function Nav() {
  const path = usePathname();
  const route = useSearchParams().get("route");
  const on = (href: string, r: string | null) =>
    path.startsWith(href) && (r === null ? !route : route === r) ? "on" : undefined;
  return (
    <nav className="site-nav" aria-label="Асосий меню">
      <Link href="/hujjatlar" className={on("/hujjatlar", null)}>Барча хулосалар</Link>
      <Link href="/hujjatlar?route=ADOPTED" className={on("/hujjatlar", "ADOPTED")}>Қабул қилинганлар</Link>
      <Link href="/hujjatlar?route=DRAFT" className={on("/hujjatlar", "DRAFT")}>Лойиҳалар</Link>
      <Link href="/#qanday">Қандай ишлайди</Link>
    </nav>
  );
}

export default function SiteHeader() {
  const { user, ready } = useAuth();
  return (
    <header className="site-header">
      <div className="wrap site-header-in">
        <Brand />
        <Suspense fallback={<nav className="site-nav" />}>
          <Nav />
        </Suspense>
        <div className="site-actions">
          <ThemeToggle />
          {ready && user && !DEMO ? (
            <Link className="btn" href="/kabinet">Кабинет</Link>
          ) : (
            <Link className="btn" href="/kirish"><span className="label-long">Платформага кириш</span><span className="label-short">Кириш</span></Link>
          )}
        </div>
      </div>
    </header>
  );
}

export function Strip() {
  return (
    <div className="strip" role="note">
      <div className="wrap">
        <span className="dot" aria-hidden />
        {DEMO ? (
          <span>
            <b>ДЕМО</b> · 20 та реал ҳужжат бўйича хулосалар. Кабинет, савол-жавоб ва муҳаррир панели сервер ишга
            туширилганда ишлайди.
          </span>
        ) : (
          <span>
            <b>РАСМИЙ ҲУҚУҚИЙ ХУЛОСА ЭМАС</b> · Хулосалар сунъий интеллект ёрдамида тайёрланади ва муҳаррир текширувидан
            ўтади. Қарордан олдин расмий матнни ўқинг.
          </span>
        )}
      </div>
    </div>
  );
}
