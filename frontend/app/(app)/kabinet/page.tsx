"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import AskBox from "@/components/AskBox";
import { Story } from "@/components/DocCard";
import RequireAuth from "@/components/RequireAuth";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { DocumentCard, Page } from "@/lib/types";

function Cabinet() {
  const { user } = useAuth();
  const [route, setRoute] = useState<"" | "ADOPTED" | "DRAFT">("");
  const [feed, setFeed] = useState<Page<DocumentCard> | null>(null);

  useEffect(() => {
    api<Page<DocumentCard>>(`/feed?page_size=30${route ? `&route=${route}` : ""}`).then(setFeed).catch(() => setFeed(null));
  }, [route, user?.sectors.length]);

  if (!user) return null;
  const first = (user.full_name || "").split(" ")[0];
  return (
    <>
      <h1 className="page-h">{first ? `Салом, ${first}` : "Иш столи"}</h1>
      <p className="page-sub">
        Соҳаларингиз бўйича сўнгги ҳужжатлар ва лойиҳалар. Саволингиз бўлса, ёрдамчига ёзинг: у расмий манбадан, банд
        рақами билан жавоб беради.
      </p>

      {user.sectors.length === 0 && (
        <div className="notice warn" style={{ marginBottom: 20 }}>
          Лента ва ёрдамчи сизга мос ҳужжатларни кўрсатиши учун <Link href="/kabinet/sohalar">соҳаларингизни танланг</Link>.
        </div>
      )}

      <AskBox />

      <section style={{ marginTop: 36 }}>
        <div className="row" style={{ marginBottom: 6 }}>
          <h2 className="card-h" style={{ margin: 0 }}>Соҳаларингиз бўйича лента</h2>
          <span className="spacer" />
          <div className="chips">
            {user.sectors.map((s) => <span key={s.id} className="chip">{s.name}</span>)}
          </div>
        </div>
        <div className="tabs" role="tablist">
          {(["", "ADOPTED", "DRAFT"] as const).map((r) => (
            <button key={r} role="tab" aria-selected={route === r} className={route === r ? "on" : undefined} onClick={() => setRoute(r)}>
              {r === "" ? "Барчаси" : r === "ADOPTED" ? "Қабул қилинган" : "Лойиҳалар"}
            </button>
          ))}
        </div>
        {!feed ? (
          <p className="muted">Юкланмоқда…</p>
        ) : feed.items.length === 0 ? (
          <div className="empty">Танланган соҳалар бўйича ҳозирча хулоса йўқ.</div>
        ) : (
          <div>{feed.items.map((d) => <Story key={d.id} doc={d} />)}</div>
        )}
      </section>
    </>
  );
}

export default function CabinetPage() {
  return (
    <RequireAuth>
      <Cabinet />
    </RequireAuth>
  );
}
