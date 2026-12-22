"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { isEditor, useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import Brand from "./Brand";
import { IconGlobe, IconHome, IconInbox, IconLayers, IconLogout, IconPlus, IconSearch, IconTarget } from "./Icons";
import ThemeToggle from "./ThemeToggle";

const PLAN = { FREE: "Бепул", PRO: "Профессионал", CORPORATE: "Корпоратив" } as const;
const ROLE = { USER: "Фойдаланувчи", EDITOR: "Муҳаррир", ADMIN: "Администратор" } as const;

/** Workspace frame of the prototype: top bar + night-green sidebar. */
export default function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  const [q, setQ] = useState("");

  if (DEMO) return <>{children}</>;

  const items = [
    { group: "Иш майдони", links: [
      { href: "/kabinet", label: "Иш столи", icon: <IconHome />, exact: true },
      { href: "/kabinet/sohalar", label: "Соҳаларим", icon: <IconTarget /> },
      { href: "/hujjatlar", label: "Барча хулосалар", icon: <IconLayers /> },
    ] },
    ...(isEditor(user)
      ? [{ group: "Муҳаррир", links: [
          { href: "/admin", label: "Кўрик навбати", icon: <IconInbox />, exact: true },
          { href: "/admin/yangi", label: "Ҳужжат қўшиш", icon: <IconPlus /> },
        ] }]
      : []),
  ];
  const isOn = (href: string, exact?: boolean) => (exact ? path === href : path.startsWith(href)) || (href === "/admin" && path.startsWith("/admin/xulosa"));
  const initials = (user?.full_name || user?.email || "?").split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();

  return (
    <div className="shell">
      <header className="topbar">
        <Brand tagline={false} href="/kabinet" />
        <form
          className="top-search"
          role="search"
          onSubmit={(e) => {
            e.preventDefault();
            router.push(`/hujjatlar${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`);
          }}
        >
          <IconSearch />
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ҳужжат номи, рақами ёки мавзуси" aria-label="Қидириш" />
        </form>
        <span className="spacer" />
        <Link href="/" className="btn ghost sm"><IconGlobe /> Сайт</Link>
        <ThemeToggle />
        {user && (
          <div className="who">
            <div className="txt">
              <div className="nm">{user.full_name || user.email}</div>
              <div className="rl">{ROLE[user.role]}{user.organization ? ` · ${user.organization}` : ""}</div>
            </div>
            <span className="avatar" aria-hidden>{initials}</span>
          </div>
        )}
        <button
          className="iconbtn"
          title="Чиқиш"
          aria-label="Чиқиш"
          onClick={() => {
            logout();
            router.push("/");
          }}
        >
          <IconLogout />
        </button>
      </header>

      <aside className="side" aria-label="Иш майдони менюси">
        {items.map((g) => (
          <div key={g.group}>
            <div className="grp">{g.group}</div>
            {g.links.map((l) => (
              <Link key={l.href} href={l.href} className={isOn(l.href, l.exact) ? "on" : undefined}>
                {l.icon} {l.label}
              </Link>
            ))}
          </div>
        ))}
        {user && (
          <div className="foot">
            <div>Тариф: <b>{PLAN[user.plan]}</b></div>
            <div style={{ color: "var(--night-muted)", marginTop: 4 }}>
              {user.sectors.length}/{user.sector_limit} соҳа · <Link href="/kabinet/sohalar">ўзгартириш</Link>
            </div>
          </div>
        )}
      </aside>

      <nav className="mobnav" aria-label="Меню">
        {items.flatMap((g) => g.links).map((l) => (
          <Link key={l.href} href={l.href} className={isOn(l.href, l.exact) ? "on" : undefined}>{l.label}</Link>
        ))}
      </nav>

      <main className="content">{children}</main>
    </div>
  );
}

