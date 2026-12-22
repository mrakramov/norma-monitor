"use client";

import Link from "next/link";
import { useState } from "react";
import { api, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ROUTE_LABEL, uzDate } from "@/lib/format";
import type { AskResult } from "@/lib/types";

const EXAMPLES = [
  "Давлат харидларида охирги ойда нима ўзгарди?",
  "Импортга оид муҳокамадаги лойиҳалар борми?",
  "Ўзини ўзи банд қилганлар учун қандай ўзгаришлар таклиф этилмоқда?",
];

export default function AskBox({ docHref = (id: number) => `/hujjat/${id}` }: { docHref?: (id: number) => string } = {}) {
  const { user } = useAuth();
  const [question, setQuestion] = useState("");
  const [deep, setDeep] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<AskResult | null>(null);
  const [rated, setRated] = useState(false);

  async function ask(q: string) {
    if (q.trim().length < 3) return;
    setBusy(true);
    setError("");
    setResult(null);
    setRated(false);
    try {
      setResult(await post<AskResult>("/ask", { question: q.trim(), deep }));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function rate(score: 1 | -1) {
    if (!result) return;
    await api(`/ask/${result.id}/feedback`, { method: "POST", body: JSON.stringify({ score }) }).catch(() => {});
    setRated(true);
  }

  return (
    <section className="card stack ask" aria-labelledby="ask-h">
      <h2 id="ask-h" className="card-h">Ёрдамчидан сўранг</h2>
      <p className="muted small">
        Ёрдамчи фақат платформадаги расмий ҳужжатлар ва тасдиқланган хулосалардан жавоб беради ва манбани кўрсатади.
        Аввал танлаган соҳаларингиз бўйича қидиради.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
        className="stack"
      >
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Масалан: «Солиқ соҳасида охирги икки ҳафтада қандай янги ҳужжатлар чиқди?»"
          rows={3}
          maxLength={1000}
        />
        <div className="row">
          <button className="btn" disabled={busy || question.trim().length < 3}>{busy ? "Қидирилмоқда…" : "Сўраш"}</button>
          {user?.can_read_detailed && (
            <label className="check small">
              <input type="checkbox" checked={deep} onChange={(e) => setDeep(e.target.checked)} />
              Чуқур таҳлил (секинроқ)
            </label>
          )}
        </div>
      </form>
      {!result && !busy && (
        <div className="chips">
          {EXAMPLES.map((q) => (
            <button key={q} type="button" className="chip" onClick={() => { setQuestion(q); ask(q); }}>
              {q}
            </button>
          ))}
        </div>
      )}
      {error && <div className="notice error">{error}</div>}
      {result && (
        <div className="stack">
          <div className={`notice ${result.found ? "info" : "warn"} answer`}>{result.answer}</div>
          {result.sources.length > 0 && (
            <div className="stack">
              <h3 style={{ fontSize: 15, margin: "8px 0 0" }}>Манбалар</h3>
              {result.sources.map((s) => (
                <div key={s.n} className={`source ${s.route === "DRAFT" ? "draft" : ""}`}>
                  <strong>[{s.n}]</strong>{" "}
                  <Link href={docHref(s.document_id)}>
                    {s.kind} {s.number}
                  </Link>{" "}
                  <span className="muted small">
                    · {ROUTE_LABEL[s.route]} · {uzDate(s.date)} · {s.label}
                  </span>
                  <div className="muted small clamp-2">{s.title}</div>
                </div>
              ))}
            </div>
          )}
          <div className="row small muted">
            <span>Бугун яна {result.remaining_today} та савол бериш мумкин.</span>
            <span className="spacer" />
            {rated ? (
              <span>Раҳмат!</span>
            ) : (
              <>
                <span>Жавоб фойдали бўлдими?</span>
                <button className="btn ghost sm" onClick={() => rate(1)}>Ҳа</button>
                <button className="btn ghost sm" onClick={() => rate(-1)}>Йўқ</button>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
