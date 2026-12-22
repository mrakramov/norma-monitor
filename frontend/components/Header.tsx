"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { isEditor, useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";

export default function Header() {
  const { user, ready, logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href)) ? "nav-link active" : "nav-link";

  return (
    <header className="topbar">
      <div className="wrap topbar-in">
        <Link href="/" className="brand">
          <span className="brand-mark" aria-hidden>НМ</span>
          NormaMonitor
        </Link>
        <nav className="nav" aria-label="Асосий меню">
          <Link href="/" className={active("/")}>Таҳлиллар</Link>
          {(user || DEMO) && <Link href="/kabinet" className={active("/kabinet")}>Кабинет</Link>}
          {(isEditor(user) || DEMO) && <Link href="/admin" className={active("/admin")}>Муҳаррир</Link>}
        </nav>
        <div className="nav-user">
          {DEMO ? (
            <span className="badge badge-warn">Демо</span>
          ) : !ready ? null : user ? (
            <>
              <span className="muted small">{user.full_name || user.email}</span>
              <button
                className="btn ghost sm"
                onClick={() => {
                  logout();
                  router.push("/");
                }}
              >
                Чиқиш
              </button>
            </>
          ) : (
            <>
              <Link href="/kirish" className="btn ghost sm">Кириш</Link>
              <Link href="/royxat" className="btn sm">Рўйхатдан ўтиш</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
