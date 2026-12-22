"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { RouteBadge } from "@/components/DocCard";
import RequireAuth from "@/components/RequireAuth";
import { api, post, put } from "@/lib/api";
import { PASSPORT_LABELS } from "@/lib/format";
import type { AdminDocument, Detailed, Issue, ShortSummary, SummaryAdmin } from "@/lib/types";

interface Payload {
  summary: SummaryAdmin;
  document: AdminDocument;
  text: string;
}

// Paragraphs are edited as plain text, separated by an empty line.
const toText = (paras: string[]) => paras.join("\n\n");
const toParas = (text: string) => text.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean);

function IssueList({ issues, field }: { issues: Issue[]; field?: string }) {
  const list = field ? issues.filter((i) => i.field === field || i.field.startsWith(`${field}.`)) : issues;
  if (!list.length) return null;
  return (
    <ul className="issues">
      {list.map((i, n) => (
        <li key={n} className={i.level}>{i.message}</li>
      ))}
    </ul>
  );
}

function Review() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [data, setData] = useState<Payload | null>(null);
  const [detailed, setDetailed] = useState<Detailed | null>(null);
  const [short, setShort] = useState<ShortSummary | null>(null);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ kind: string; text: string } | null>(null);
  const [instructions, setInstructions] = useState("");

  useEffect(() => {
    api<Payload>(`/admin/summaries/${id}`).then((d) => {
      setData(d);
      setDetailed(d.summary.detailed);
      setShort(d.summary.short);
    });
  }, [id]);

  if (!data || !detailed || !short) return <p className="muted">Юкланмоқда…</p>;
  const s = data.summary;
  const doc = data.document;
  const errors = s.issues.filter((i) => i.level === "error").length;
  const editable = s.status === "DRAFT" || s.status === "APPROVED";

  async function run(fn: () => Promise<unknown>, ok: string) {
    setBusy(true);
    setMsg(null);
    try {
      await fn();
      setMsg({ kind: "ok", text: ok });
    } catch (e) {
      setMsg({ kind: "error", text: (e as Error).message });
    } finally {
      setBusy(false);
    }
  }

  const save = () =>
    run(async () => {
      const updated = await put<SummaryAdmin>(`/admin/summaries/${id}`, { detailed, short });
      setData({ ...data, summary: updated });
      setShort(updated.short);
      setDirty(false);
    }, "Сақланди, текширув янгиланди.");

  const approve = (force: boolean) =>
    run(async () => {
      if (dirty) await put<SummaryAdmin>(`/admin/summaries/${id}`, { detailed, short });
      await post(`/admin/summaries/${id}/approve`, { force });
      router.push("/admin");
    }, "Тасдиқланди.");

  const reject = () => {
    const reason = window.prompt("Рад этиш сабаби");
    if (!reason) return;
    run(async () => {
      await post(`/admin/summaries/${id}/reject`, { reason });
      router.push("/admin");
    }, "Рад этилди.");
  };

  const regenerate = () =>
    run(async () => {
      await post(`/admin/documents/${doc.id}/process`, { instructions });
    }, "AI янги қоралама ёзмоқда. Бир-икки дақиқадан кейин навбатда пайдо бўлади.");

  const setSection = (key: string, text: string) => {
    setDetailed({ ...detailed, sections: detailed.sections.map((x) => (x.key === key ? { ...x, paragraphs: toParas(text) } : x)) });
    setDirty(true);
  };
  const setPassport = (key: string, value: string) => {
    setDetailed({ ...detailed, passport: { ...detailed.passport, [key]: value } });
    setDirty(true);
  };

  return (
    <div className="stack">
      <div className="row">
        <Link href="/admin" className="back-link" style={{ margin: 0 }}>← Навбатга қайтиш</Link>
        <span className="spacer" />
        <RouteBadge route={doc.route} />
        <span className="small muted">
          {doc.number} · версия {s.version} · {s.status} · {s.model}
        </span>
      </div>
      <h1 className="page-h" style={{ fontSize: 26 }}>{doc.title || doc.number}</h1>

      <div className="grid-2" style={{ alignItems: "start" }}>
        <div className="stack">
          <section className="card stack">
            <h2 className="card-h">Қисқа хулоса (Telegram)</h2>
            <IssueList issues={s.issues} field="short" />
            <div>
              <label>Сарлавҳа ({short.headline.length}/90)</label>
              <input
                disabled={!editable}
                value={short.headline}
                onChange={(e) => { setShort({ ...short, headline: e.target.value }); setDirty(true); }}
              />
            </div>
            <p className="small muted">{short.status_line}</p>
            {short.answers.map((a, i) => (
              <div key={a.question}>
                <label>{a.question}</label>
                <textarea
                  rows={2}
                  disabled={!editable}
                  value={a.answer}
                  onChange={(e) => {
                    const answers = short.answers.map((x, j) => (j === i ? { ...x, answer: e.target.value } : x));
                    setShort({ ...short, answers });
                    setDirty(true);
                  }}
                />
              </div>
            ))}
            <details>
              <summary className="small">Telegram пост кўриниши (сақлангандан кейин янгиланади)</summary>
              <div className="tg-bubble" dangerouslySetInnerHTML={{ __html: s.telegram_text.replace(/\n/g, "<br/>") }} />
            </details>
          </section>

          <section className="card stack">
            <h2 className="card-h">Батафсил хулоса</h2>
            <h3>Паспорт</h3>
            {Object.entries(detailed.passport).map(([k, v]) => (
              <div key={k}>
                <label>{PASSPORT_LABELS[k] || k}</label>
                <input disabled={!editable} value={v} onChange={(e) => setPassport(k, e.target.value)} />
              </div>
            ))}
            <IssueList issues={s.issues} field="passport" />
            <IssueList issues={s.issues} field="sections" />
            {detailed.sections.map((sec, i) => (
              <div key={sec.key}>
                <label>{i + 1}. {sec.title}</label>
                <IssueList issues={s.issues.filter((x) => x.field === `sections.${sec.key}`)} />
                <textarea
                  rows={Math.max(4, sec.paragraphs.length * 4)}
                  disabled={!editable}
                  value={toText(sec.paragraphs)}
                  onChange={(e) => setSection(sec.key, e.target.value)}
                />
              </div>
            ))}
            <p className="muted small">Абзацларни бўш сатр билан ажратинг. Абзац 3 гап ва 480 белгигача.</p>
          </section>
        </div>

        <div className="stack sticky">
          <section className="card stack">
            <h2 className="card-h">Қарор</h2>
            {errors > 0 ? (
              <div className="notice error small">{errors} та хато бор. Тузатиб сақланг ёки масъулиятни олиб тасдиқланг.</div>
            ) : (
              <div className="notice ok small">Намуна қоидалари бўйича хато йўқ.</div>
            )}
            {msg && <div className={`notice ${msg.kind} small`}>{msg.text}</div>}
            {editable && (
              <div className="row">
                <button className="btn ghost" disabled={busy || !dirty} onClick={save}>Сақлаш ва текшириш</button>
                {s.status === "DRAFT" && (
                  <>
                    <button className="btn ok" disabled={busy} onClick={() => approve(errors > 0 && window.confirm("Хатолар бор. Барибир тасдиқлайсизми?"))}>
                      Тасдиқлаш
                    </button>
                    <button className="btn danger" disabled={busy} onClick={reject}>Рад этиш</button>
                  </>
                )}
              </div>
            )}
            <div>
              <label htmlFor="ins">AI'га кўрсатма билан қайта ёздириш</label>
              <textarea id="ins" rows={2} value={instructions} onChange={(e) => setInstructions(e.target.value)} placeholder="Масалан: 3-бандни тўлиқроқ ёрит, жарима миқдорини қўш" />
              <button className="btn ghost sm" style={{ marginTop: 8 }} disabled={busy} onClick={regenerate}>Қайта ёздириш</button>
            </div>
          </section>
          <section className="card">
            <h2 className="card-h">Ҳужжат матни</h2>
            <p className="small">
              <a href={doc.url} target="_blank" rel="noreferrer">{doc.url}</a>
            </p>
            {data.text ? <div className="doc-text">{data.text}</div> : <p className="muted small">Матн сақланмаган (прототипдан кўчирилган хулоса).</p>}
          </section>
        </div>
      </div>
    </div>
  );
}

export default function ReviewEditor() {
  return (
    <RequireAuth editor>
      <Review />
    </RequireAuth>
  );
}
