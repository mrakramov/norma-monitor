"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Story } from "@/components/DocCard";
import { useTg } from "@/components/TgProvider";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { BASE_PATH, DEMO } from "@/lib/demo";
import type { DocumentCard, Page } from "@/lib/types";

const docHref = (id: number) => `/tg/hujjat?id=${id}`;

/** Mini App home: the user's sector feed (or the newest summaries). */
export default function TgHome() {
  const { ready } = useTg();
  const { user, ready: authReady } = useAuth();
  const [route, setRoute] = useState<"" | "ADOPTED" | "DRAFT">("");
  const [items, setItems] = useState<DocumentCard[] | null>(null);
  const personal = !DEMO && !!user && user.sectors.length > 0;

  useEffect(() => {
    if (!ready || !authReady) return;
    (async () => {
      try {
        if (DEMO) {
          const all: DocumentCard[] = await fetch(`${BASE_PATH}/demo/documents.json`).then((r) => r.json());
          setItems(all.filter((d) => !route || d.route === route).slice(0, 30));
        } else {
          const q = `page_size=30${route ? `&route=${route}` : ""}`;
          const page = await api<Page<DocumentCard>>(personal ? `/feed?${q}` : `/documents?${q}`);
          setItems(page.items);
        }
      } catch {
        setItems([]);
      }
    })();
  }, [ready, authReady, route, personal]);

  return (
    <>
      <h1 className="tg-h">{personal ? "Соҳаларингиз бўйича" : "Сўнгги хулосалар"}</h1>
      {personal ? (
        <div className="chips" style={{ marginBottom: 12 }}>
          {user!.sectors.map((s) => <span key={s.id} className="chip">{s.name}</span>)}
        </div>
      ) : (
        !DEMO && user && (
          <div className="notice warn small" style={{ marginBottom: 12 }}>
            Сизга тегишли ҳужжатларни кўриш ва хабар олиш учун <Link href="/tg/sohalar">соҳаларингизни танланг</Link>.
          </div>
        )
      )}
      <div className="tabs" role="tablist">
        {(["", "ADOPTED", "DRAFT"] as const).map((r) => (
          <button key={r} role="tab" aria-selected={route === r} className={route === r ? "on" : undefined} onClick={() => setRoute(r)}>
            {r === "" ? "Барчаси" : r === "ADOPTED" ? "Қабул қилинган" : "Лойиҳалар"}
          </button>
        ))}
      </div>
      {!items ? (
        <p className="muted">Юкланмоқда…</p>
      ) : items.length === 0 ? (
        <div className="empty">Ҳозирча хулоса йўқ.</div>
      ) : (
        items.map((d) => <Story key={d.id} doc={d} href={docHref(d.id)} />)
      )}
    </>
  );
}
