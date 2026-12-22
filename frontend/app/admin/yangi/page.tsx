"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import RequireAuth from "@/components/RequireAuth";
import { api, post } from "@/lib/api";
import type { AdminDocument, Route } from "@/lib/types";

function NewDocument() {
  const router = useRouter();
  const [mode, setMode] = useState<"text" | "pdf">("text");
  const [route, setRoute] = useState<Route>("ADOPTED");
  const [meta, setMeta] = useState({ url: "", title: "", kind: "", number: "", authority: "", doc_date: "", discussion_end: "" });
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (k: keyof typeof meta) => (e: React.ChangeEvent<HTMLInputElement>) => setMeta({ ...meta, [k]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "text") {
        await post<AdminDocument>("/admin/documents", {
          route,
          ...meta,
          doc_date: meta.doc_date || null,
          discussion_end: meta.discussion_end || null,
          text,
        });
      } else {
        if (!file) throw new Error("PDF файлни танланг");
        const fd = new FormData();
        fd.append("file", file);
        fd.append("route", route);
        Object.entries(meta).forEach(([k, v]) => v && fd.append(k, v));
        await api<AdminDocument>("/admin/documents/upload", { method: "POST", body: fd });
      }
      router.push("/admin");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="wrap narrow">
      <form className="card stack" onSubmit={submit}>
        <h1>Ҳужжат қўшиш</h1>
        <p className="muted small">
          Ҳужжат қўшилгач, Claude уни соҳага ажратади ва намуна бўйича батафсил ва қисқа хулоса қораламасини ёзади.
          Қоралама кўрик навбатига тушади. Скан PDF ҳам қабул қилинади.
        </p>
        <div className="row">
          <label className="row" style={{ fontWeight: 400, margin: 0 }}>
            <input type="radio" style={{ width: "auto" }} checked={route === "ADOPTED"} onChange={() => setRoute("ADOPTED")} /> Қабул қилинган НҲҲ
          </label>
          <label className="row" style={{ fontWeight: 400, margin: 0 }}>
            <input type="radio" style={{ width: "auto" }} checked={route === "DRAFT"} onChange={() => setRoute("DRAFT")} /> НҲҲ лойиҳаси
          </label>
        </div>
        <div className="grid-2">
          <div><label htmlFor="url">Расмий манба (URL)</label><input id="url" value={meta.url} onChange={set("url")} placeholder="https://lex.uz/docs/..." /></div>
          <div><label htmlFor="number">Рақами</label><input id="number" value={meta.number} onChange={set("number")} placeholder="ПҚ-411 ёки ID-40060" /></div>
          <div><label htmlFor="kind">Тури</label><input id="kind" value={meta.kind} onChange={set("kind")} placeholder="Президент қарори" /></div>
          <div><label htmlFor="authority">{route === "DRAFT" ? "Ишлаб чиқувчи" : "Қабул қилган орган"}</label><input id="authority" value={meta.authority} onChange={set("authority")} /></div>
          <div><label htmlFor="doc_date">Сана</label><input id="doc_date" type="date" value={meta.doc_date} onChange={set("doc_date")} /></div>
          {route === "DRAFT" && <div><label htmlFor="discussion_end">Муҳокама тугаши</label><input id="discussion_end" type="date" value={meta.discussion_end} onChange={set("discussion_end")} /></div>}
        </div>
        <div><label htmlFor="title">Номи</label><input id="title" value={meta.title} onChange={set("title")} /></div>
        <p className="muted small">Бўш қолган майдонларни Claude ҳужжат матнидан тўлдиради.</p>

        <nav className="tabs">
          <a href="#" className={`tab ${mode === "text" ? "active" : ""}`} onClick={(e) => { e.preventDefault(); setMode("text"); }}>Матн</a>
          <a href="#" className={`tab ${mode === "pdf" ? "active" : ""}`} onClick={(e) => { e.preventDefault(); setMode("pdf"); }}>PDF файл</a>
        </nav>
        {mode === "text" ? (
          <div>
            <label htmlFor="text">Ҳужжатнинг тўлиқ матни</label>
            <textarea id="text" rows={14} value={text} onChange={(e) => setText(e.target.value)} required placeholder="Расмий манбадан матнни шу ерга қўйинг" />
          </div>
        ) : (
          <div>
            <label htmlFor="file">PDF (30 МБ гача)</label>
            <input id="file" type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </div>
        )}
        {error && <div className="notice error">{error}</div>}
        <div className="row">
          <button className="btn" disabled={busy}>{busy ? "Юборилмоқда…" : "Қўшиш ва AI қораламасини ёзиш"}</button>
        </div>
      </form>
    </div>
  );
}

export default function NewDocumentPage() {
  return (
    <RequireAuth editor>
      <NewDocument />
    </RequireAuth>
  );
}
