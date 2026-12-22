"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import AskBox from "@/components/AskBox";
import DocCard from "@/components/DocCard";
import RequireAuth from "@/components/RequireAuth";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { DocumentCard, Page } from "@/lib/types";

const PLAN = { FREE: "Бепул", PRO: "Профессионал", CORPORATE: "Корпоратив" } as const;

function Cabinet() {
  const { user } = useAuth();
  const [route, setRoute] = useState<"" | "ADOPTED" | "DRAFT">("");
  const [feed, setFeed] = useState<Page<DocumentCard> | null>(null);

  useEffect(() => {
    api<Page<DocumentCard>>(`/feed?page_size=30${route ? `&route=${route}` : ""}`).then(setFeed).catch(() => setFeed(null));
  }, [route, user?.sectors.length]);

  if (!user) return null;
  return (
    <div className="wrap stack">
      <div className="row">
        <div>
          <h1 style={{ marginBottom: 4 }}>Салом{user.full_name ? `, ${user.full_name}` : ""}</h1>
          <p className="muted small" style={{ margin: 0 }}>
            Тариф: {PLAN[user.plan]} · Соҳалар: {user.sectors.length ? user.sectors.map((s) => s.name).join(", ") : "танланмаган"}
          </p>
        </div>
        <span className="spacer" />
        <Link className="btn ghost" href="/kabinet/sohalar">Соҳаларни ўзгартириш</Link>
      </div>

      {user.sectors.length === 0 && (
        <div className="notice warn">
          Лента ва ёрдамчи сизга мос ҳужжатларни кўрсатиши учун <Link href="/kabinet/sohalar">соҳаларингизни танланг</Link>.
        </div>
      )}

      <AskBox />

      <section>
        <h2>Соҳаларингиз бўйича янгиликлар</h2>
        <nav className="tabs">
          {(["", "ADOPTED", "DRAFT"] as const).map((r) => (
            <a key={r} href="#" className={`tab ${route === r ? "active" : ""}`} onClick={(e) => { e.preventDefault(); setRoute(r); }}>
              {r === "" ? "Барчаси" : r === "ADOPTED" ? "Қабул қилинган" : "Лойиҳалар"}
            </a>
          ))}
        </nav>
        {!feed ? (
          <p className="muted">Юкланмоқда…</p>
        ) : feed.items.length === 0 ? (
          <div className="notice info">Танланган соҳалар бўйича ҳозирча хулоса йўқ.</div>
        ) : (
          <div className="list">
            {feed.items.map((d) => (
              <DocCard key={d.id} doc={d} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default function CabinetPage() {
  return (
    <RequireAuth>
      <Cabinet />
    </RequireAuth>
  );
}
