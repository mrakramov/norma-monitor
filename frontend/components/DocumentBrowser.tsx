"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import DocCard from "@/components/DocCard";
import { IconSearch } from "@/components/Icons";
import { api } from "@/lib/api";
import { BASE_PATH, canonical, DEMO } from "@/lib/demo";
import type { DocumentCard, Page, Route, Sector } from "@/lib/types";

type DemoDoc = DocumentCard & { search: string };
type Counts = { all: number; ADOPTED: number; DRAFT: number };
const PAGE = 18;

// --- Demo data (static site): filtered in the browser ---
let demoCache: Promise<{ docs: DemoDoc[]; sectors: Sector[] }> | null = null;
function loadDemo() {
  demoCache ??= Promise.all([
    fetch(`${BASE_PATH}/demo/documents.json`).then((r) => r.json()),
    fetch(`${BASE_PATH}/demo/sectors.json`).then((r) => r.json()),
  ]).then(([docs, sectors]) => ({ docs, sectors }));
  return demoCache;
}

function demoFilter(docs: DemoDoc[], q: string, sector: string, route: string) {
  const words = canonical(q).split(" ").filter((w) => w.length >= 2);
  return docs.filter(
    (d) =>
      (!route || d.route === route) &&
      (!sector || d.sectors.some((s) => String(s.id) === sector)) &&
      words.every((w) => d.search.includes(w)),
  );
}

export default function DocumentBrowser({ docHref }: { docHref?: (id: number) => string } = {}) {
  const params = useSearchParams();
  const router = useRouter();
  const path = usePathname();
  const route = (params.get("route") as Route | null) ?? "";
  const q = params.get("q") ?? "";
  const sector = params.get("sector") ?? "";

  const [query, setQuery] = useState(q);
  const [sectors, setSectors] = useState<Sector[]>([]);
  const [items, setItems] = useState<DocumentCard[] | null>(null);
  const [counts, setCounts] = useState<Counts | null>(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => setQuery(q), [q]);

  const setParam = (next: Record<string, string>) => {
    const p = new URLSearchParams(params.toString());
    Object.entries(next).forEach(([k, v]) => (v ? p.set(k, v) : p.delete(k)));
    const s = p.toString();
    router.replace(s ? `${path}?${s}` : path, { scroll: false });
  };

  useEffect(() => {
    setPage(1);
  }, [route, q, sector]);

  useEffect(() => {
    let cancelled = false;
    setError("");
    (async () => {
      try {
        if (DEMO) {
          const { docs, sectors } = await loadDemo();
          if (cancelled) return;
          setSectors(sectors);
          const base = demoFilter(docs, q, sector, "");
          const list = route ? base.filter((d) => d.route === route) : base;
          setCounts({ all: base.length, ADOPTED: base.filter((d) => d.route === "ADOPTED").length, DRAFT: base.filter((d) => d.route === "DRAFT").length });
          setTotal(list.length);
          setItems(list.slice(0, page * PAGE));
          return;
        }
        const qs = (r: string, size: number, pg = 1) => {
          const p = new URLSearchParams({ page: String(pg), page_size: String(size) });
          if (r) p.set("route", r);
          if (q) p.set("q", q);
          if (sector) p.set("sector", sector);
          return `/documents?${p}`;
        };
        const [list, all, adopted, draft, secs] = await Promise.all([
          api<Page<DocumentCard>>(qs(route, PAGE * page)),
          api<Page<DocumentCard>>(qs("", 1)),
          api<Page<DocumentCard>>(qs("ADOPTED", 1)),
          api<Page<DocumentCard>>(qs("DRAFT", 1)),
          sectors.length ? Promise.resolve(sectors) : api<Sector[]>("/sectors"),
        ]);
        if (cancelled) return;
        setItems(list.items);
        setTotal(list.total);
        setCounts({ all: all.total, ADOPTED: adopted.total, DRAFT: draft.total });
        setSectors(secs);
      } catch {
        if (!cancelled) setError("Сервер билан алоқа йўқ. Бироздан сўнг қайта уриниб кўринг.");
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [route, q, sector, page]);

  const pills = useMemo(
    () =>
      [
        { r: "", label: "Барчаси", n: counts?.all },
        { r: "ADOPTED", label: "Қабул қилинган НҲҲлар", n: counts?.ADOPTED },
        { r: "DRAFT", label: "НҲҲ лойиҳалари", n: counts?.DRAFT },
      ] as const,
    [counts],
  );

  return (
    <>
      <form
        className="searchbar"
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          setParam({ q: query.trim() });
        }}
      >
        <div className="f">
          <label htmlFor="q">Ҳужжат, рақам ёки мавзу</label>
          <input id="q" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Масалан: давлат харидлари, soliq, ПҚ-411" />
        </div>
        <div className="f">
          <label htmlFor="sector">Соҳа</label>
          <select id="sector" value={sector} onChange={(e) => setParam({ sector: e.target.value })}>
            <option value="">Барча соҳалар</option>
            {sectors.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>
        <button className="btn" type="submit">
          <IconSearch /> Қидириш
        </button>
      </form>

      <div className="pills" role="tablist" aria-label="Ҳужжат тури" style={{ marginBottom: 20 }}>
        {pills.map((p) => (
          <button key={p.r} type="button" role="tab" aria-selected={route === p.r} className={`pill ${route === p.r ? "on" : ""}`} onClick={() => setParam({ route: p.r })}>
            {p.label} {p.n !== undefined && <span className="n">{p.n}</span>}
          </button>
        ))}
      </div>

      {error ? (
        <div className="notice error">{error}</div>
      ) : !items ? (
        <p className="muted">Юкланмоқда…</p>
      ) : items.length === 0 ? (
        <div className="empty">
          <p className="serif" style={{ fontSize: 22, color: "var(--ink)", margin: "0 0 6px" }}>Ҳеч нарса топилмади</p>
          <p style={{ margin: 0 }}>Бошқа сўз билан қидиринг ёки соҳа филтрини олиб ташланг.</p>
        </div>
      ) : (
        <>
          <div className="results">
            <span>
              Топилди: <b className="num" style={{ color: "var(--ink)" }}>{total}</b>
              {q && <> · «{q}»</>}
            </span>
            {(q || sector || route) && (
              <button type="button" className="btn ghost sm" onClick={() => router.replace(path, { scroll: false })}>
                Филтрларни тозалаш
              </button>
            )}
          </div>
          <div className="cards">
            {items.map((d) => (
              <DocCard key={d.id} doc={d} href={docHref?.(d.id)} />
            ))}
          </div>
          {items.length < total && (
            <div style={{ textAlign: "center", marginTop: 28 }}>
              <button type="button" className="btn sub" onClick={() => setPage(page + 1)}>
                Яна кўрсатиш
              </button>
            </div>
          )}
        </>
      )}
    </>
  );
}
