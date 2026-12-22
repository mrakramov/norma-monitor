"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { RouteBadge } from "@/components/DocCard";
import RequireAuth from "@/components/RequireAuth";
import { api, post } from "@/lib/api";
import { IconPlus } from "@/components/Icons";
import { shortDate } from "@/lib/format";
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

  const kpi = (v: number, k: string) => (
    <div className={`kpi ${v === 0 ? "zero" : ""}`}>
      <div className="v">{v}</div>
      <div className="k">{k}</div>
    </div>
  );

  return (
    <div className="stack">
      <div className="row">
        <div>
          <h1 className="page-h">Муҳаррир панели</h1>
          <p className="page-sub" style={{ margin: 0 }}>AI қораламалари тасдиқланмагунча ўқувчиларга кўринмайди.</p>
        </div>
        <span className="spacer" />
        <Link className="btn" href="/admin/yangi"><IconPlus /> Ҳужжат қўшиш</Link>
      </div>

      {stats && (
        <div className="kpis">
          {kpi(stats.drafts_waiting, "Кўрикни кутаётган қоралама")}
          {kpi(stats.documents.PUBLISHED ?? 0, "Эълон қилинган ҳужжат")}
          {kpi((stats.documents.FAILED ?? 0) + (stats.documents.NEEDS_OCR ?? 0), "Хато ёки матнсиз")}
          {kpi(stats.questions, `Савол (${stats.questions_not_found} тасига жавоб топилмаган)`)}
          {kpi(stats.users, "Фойдаланувчи")}
        </div>
      )}

      <section>
        <div className="row" style={{ margin: "18px 0 10px" }}>
          <h2 className="card-h" style={{ margin: 0 }}>Кўрик навбати</h2>
          <span className="spacer" />
          <button className="btn ghost sm" onClick={load}>Янгилаш</button>
        </div>
        {!queue ? (
          <p className="muted">Юкланмоқда…</p>
        ) : queue.length === 0 ? (
          <div className="empty">Навбат бўш. Янги ҳужжат қўшилганда AI қораламаси шу ерда пайдо бўлади.</div>
        ) : (
          <div className="tablewrap">
            <table className="table">
              <thead>
                <tr><th>Ҳужжат</th><th>Сарлавҳа</th><th>Текширув</th><th /></tr>
              </thead>
              <tbody>
                {queue.map((q) => (
                  <tr key={q.summary_id}>
                    <td style={{ whiteSpace: "nowrap" }}><RouteBadge route={q.route} /><div className="small" style={{ marginTop: 6 }}>{q.number}</div></td>
                    <td>{q.headline || q.title}</td>
                    <td className="small">
                      {q.errors > 0 ? <span className="badge b-stop">{q.errors} хато</span> : <span className="badge b-ok">хатосиз</span>}{" "}
                      {q.warnings > 0 && <span className="badge b-warn">{q.warnings} огоҳлантириш</span>}
                    </td>
                    <td><Link className="btn sm" href={`/admin/xulosa/${q.summary_id}`}>Кўриш</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section>
        <div className="row" style={{ margin: "26px 0 10px" }}>
          <h2 className="card-h" style={{ margin: 0 }}>Ҳужжатлар</h2>
          <span className="spacer" />
          <select value={filter} onChange={(e) => setFilter(e.target.value)} style={{ width: 230 }} aria-label="Ҳолат">
            <option value="">Барча ҳолатлар</option>
            {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        {docs && (
          <div className="tablewrap">
            <table className="table">
              <thead><tr><th>№</th><th>Ҳужжат</th><th>Ҳолат</th><th>Сана</th><th /></tr></thead>
              <tbody>
                {docs.items.map((d) => (
                  <tr key={d.id}>
                    <td className="small num">{d.id}</td>
                    <td>
                      <RouteBadge route={d.route} /> <strong className="small">{d.number}</strong>
                      <div className="small clamp-2" style={{ marginTop: 4 }}>{d.title || d.url}</div>
                      {d.error && <div className="small" style={{ color: "var(--stop)" }}>{d.error}</div>}
                    </td>
                    <td className="small">{STATUS[d.status] ?? d.status}</td>
                    <td className="small num" style={{ whiteSpace: "nowrap" }}>{shortDate(d.doc_date)}</td>
                    <td>
                      {(d.status === "FAILED" || d.status === "TEXT_READY") && d.text_length > 0 && (
                        <button className="btn sub sm" onClick={() => retry(d.id)}>Қайта ишлаш</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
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
