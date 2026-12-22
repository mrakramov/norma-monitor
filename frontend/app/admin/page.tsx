"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { RouteBadge } from "@/components/DocCard";
import RequireAuth from "@/components/RequireAuth";
import { api, post } from "@/lib/api";
import { uzDate } from "@/lib/format";
import type { AdminDocument, Page, QueueItem } from "@/lib/types";

const STATUS: Record<string, string> = {
  NEW: "Янги",
  NEEDS_OCR: "Скан, матн керак",
  TEXT_READY: "Навбатда",
  PROCESSING: "AI ишламоқда",
  SUMMARIZED: "Кўрикни кутмоқда",
  PUBLISHED: "Эълон қилинган",
  FAILED: "Хато",
};

interface Stats {
  documents: Record<string, number>;
  drafts_waiting: number;
  users: number;
  questions: number;
  questions_not_found: number;
}

function Admin() {
  const [queue, setQueue] = useState<QueueItem[] | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [docs, setDocs] = useState<Page<AdminDocument> | null>(null);
  const [filter, setFilter] = useState("");

  const load = () => {
    api<QueueItem[]>("/admin/queue").then(setQueue).catch(() => setQueue([]));
    api<Stats>("/admin/stats").then(setStats).catch(() => setStats(null));
  };
  useEffect(load, []);
  const loadDocs = useCallback(() => {
    api<Page<AdminDocument>>(`/admin/documents?page_size=50${filter ? `&status=${filter}` : ""}`).then(setDocs).catch(() => setDocs(null));
  }, [filter]);
  useEffect(loadDocs, [loadDocs]);

  async function retry(id: number) {
    await post(`/admin/documents/${id}/process`, { instructions: "" }).catch((e) => alert((e as Error).message));
    loadDocs();
  }

  return (
    <div className="wrap stack">
      <div className="row">
        <h1 style={{ margin: 0 }}>Муҳаррир панели</h1>
        <span className="spacer" />
        <Link className="btn" href="/admin/yangi">Ҳужжат қўшиш</Link>
      </div>

      {stats && (
        <div className="stats">
          <div className="card"><div className="stat">{stats.drafts_waiting}</div><div className="muted small">Кўрикни кутаётган қоралама</div></div>
          <div className="card"><div className="stat">{stats.documents.PUBLISHED ?? 0}</div><div className="muted small">Эълон қилинган ҳужжат</div></div>
          <div className="card"><div className="stat">{(stats.documents.FAILED ?? 0) + (stats.documents.NEEDS_OCR ?? 0)}</div><div className="muted small">Хато ёки матнсиз</div></div>
          <div className="card"><div className="stat">{stats.questions}</div><div className="muted small">Савол ({stats.questions_not_found} тасига жавоб топилмаган)</div></div>
          <div className="card"><div className="stat">{stats.users}</div><div className="muted small">Фойдаланувчи</div></div>
        </div>
      )}

      <section className="card">
        <h2>Кўрик навбати</h2>
        <p className="muted small">AI қораламалари. Муҳокама муддати яқин лойиҳалар биринчи турибди. Тасдиқланмагунча ўқувчиларга кўринмайди.</p>
        {!queue ? (
          <p className="muted">Юкланмоқда…</p>
        ) : queue.length === 0 ? (
          <p className="muted">Навбат бўш.</p>
        ) : (
          <table className="t">
            <thead>
              <tr><th>Ҳужжат</th><th>Сарлавҳа</th><th>Текширув</th><th /></tr>
            </thead>
            <tbody>
              {queue.map((q) => (
                <tr key={q.summary_id}>
                  <td><RouteBadge route={q.route} /> <div className="small">{q.number}</div></td>
                  <td>{q.headline || q.title}</td>
                  <td className="small">
                    {q.errors > 0 ? <span className="badge badge-stop">{q.errors} хато</span> : <span className="badge badge-adopted">хатосиз</span>}{" "}
                    {q.warnings > 0 && <span className="badge badge-warn">{q.warnings} огоҳлантириш</span>}
                  </td>
                  <td><Link className="btn sm" href={`/admin/xulosa/${q.summary_id}`}>Кўриш</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="card">
        <div className="row">
          <h2 style={{ margin: 0 }}>Ҳужжатлар</h2>
          <span className="spacer" />
          <select value={filter} onChange={(e) => setFilter(e.target.value)} style={{ width: 220 }} aria-label="Ҳолат">
            <option value="">Барча ҳолатлар</option>
            {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        {docs && (
          <table className="t" style={{ marginTop: 12 }}>
            <thead><tr><th>№</th><th>Ҳужжат</th><th>Ҳолат</th><th>Сана</th><th /></tr></thead>
            <tbody>
              {docs.items.map((d) => (
                <tr key={d.id}>
                  <td className="small">{d.id}</td>
                  <td>
                    <RouteBadge route={d.route} /> <strong className="small">{d.number}</strong>
                    <div className="small clamp-2">{d.title || d.url}</div>
                    {d.error && <div className="small" style={{ color: "var(--stop)" }}>{d.error}</div>}
                  </td>
                  <td className="small">{STATUS[d.status] ?? d.status}</td>
                  <td className="small">{uzDate(d.doc_date)}</td>
                  <td>
                    {(d.status === "FAILED" || d.status === "TEXT_READY") && d.text_length > 0 && (
                      <button className="btn ghost sm" onClick={() => retry(d.id)}>Қайта ишлаш</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      <p className="muted small">
        Тасдиқланган хулосалар: <Link href="/">очиқ сайтда</Link>. Янгилаш учун саҳифани қайта юкланг.{" "}
        <button className="btn ghost sm" onClick={load}>Навбатни янгилаш</button>
      </p>
    </div>
  );
}

export default function AdminPage() {
  return (
    <RequireAuth editor>
      <Admin />
    </RequireAuth>
  );
}
