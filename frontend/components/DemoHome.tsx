"use client";

import { useEffect, useMemo, useState } from "react";
import DocCard from "@/components/DocCard";
import { BASE_PATH, canonical } from "@/lib/demo";
import type { DocumentDetail, Sector } from "@/lib/types";

type DemoDoc = DocumentDetail & { search: string };
const PAGE = 20;

/** Home page of the static demo: filters the bundled documents in the browser. */
export default function DemoHome() {
  const [docs, setDocs] = useState<DemoDoc[] | null>(null);
  const [sectors, setSectors] = useState<Sector[]>([]);
  const [route, setRoute] = useState<"" | "ADOPTED" | "DRAFT">("");
  const [q, setQ] = useState("");
  const [sector, setSector] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    fetch(`${BASE_PATH}/demo/documents.json`).then((r) => r.json()).then(setDocs).catch(() => setDocs([]));
    fetch(`${BASE_PATH}/demo/sectors.json`).then((r) => r.json()).then(setSectors).catch(() => setSectors([]));
  }, []);

  const filtered = useMemo(() => {
    if (!docs) return [];
    const words = canonical(q).split(" ").filter((w) => w.length >= 2);
    return docs.filter(
      (d) =>
        (!route || d.route === route) &&
        (!sector || d.sectors.some((s) => String(s.id) === sector)) &&
        words.every((w) => d.search.includes(w)),
    );
  }, [docs, route, sector, q]);

  useEffect(() => setPage(1), [route, sector, q]);
  const pages = Math.ceil(filtered.length / PAGE);
  const shown = filtered.slice((page - 1) * PAGE, page * PAGE);

  return (
    <div className="wrap">
      <section className="hero">
        <h1>Қонунчиликдаги ўзгаришлар, бизнес тилида</h1>
        <p>
          Қабул қилинган норматив-ҳуқуқий ҳужжатлар ва жамоатчилик муҳокамасидаги лойиҳалар бўйича қисқа ва батафсил
          хулосалар: нима ўзгарди, кимга тегишли, қачондан ва нима қилиш керак.
        </p>
      </section>

      <div className="row" style={{ marginBottom: 16 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Қидириш: масалан, «давлат харидлари» ёки «soliq»" style={{ flex: "1 1 320px" }} aria-label="Қидириш" />
        <select value={sector} onChange={(e) => setSector(e.target.value)} style={{ flex: "0 1 260px" }} aria-label="Соҳа">
          <option value="">Барча соҳалар</option>
          {sectors.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
      </div>

      <nav className="tabs" aria-label="Ҳужжат тури">
        {(["", "ADOPTED", "DRAFT"] as const).map((r) => (
          <a key={r} href="#" className={`tab ${route === r ? "active" : ""}`} onClick={(e) => { e.preventDefault(); setRoute(r); }}>
            {r === "" ? "Барчаси" : r === "ADOPTED" ? "Қабул қилинган НҲҲ" : "НҲҲ лойиҳалари"}
          </a>
        ))}
      </nav>

      {!docs ? (
        <p className="muted">Юкланмоқда…</p>
      ) : filtered.length === 0 ? (
        <div className="notice info">Бу филтр бўйича хулоса топилмади.</div>
      ) : (
        <>
          <p className="muted small">Жами: {filtered.length}</p>
          <div className="list">
            {shown.map((d) => (
              <DocCard key={d.id} doc={d} />
            ))}
          </div>
          {pages > 1 && (
            <div className="row" style={{ marginTop: 20 }}>
              {page > 1 && <button className="btn ghost sm" onClick={() => setPage(page - 1)}>Олдинги</button>}
              <span className="muted small">{page} / {pages}</span>
              {page < pages && <button className="btn ghost sm" onClick={() => setPage(page + 1)}>Кейинги</button>}
            </div>
          )}
        </>
      )}
    </div>
  );
}
