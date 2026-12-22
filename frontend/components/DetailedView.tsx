"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { isEditor, useAuth } from "@/lib/auth";
import { PASSPORT_LABELS } from "@/lib/format";
import { DEMO } from "@/lib/demo";
import type { Detailed, DocumentDetail } from "@/lib/types";

export function DetailedBody({ detailed }: { detailed: Detailed }) {
  return (
    <>
      <dl className="passport card">
        {Object.entries(detailed.passport)
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k} style={{ display: "contents" }}>
              <dt>{PASSPORT_LABELS[k] || k}</dt>
              <dd>{v.startsWith("http") ? <a href={v} target="_blank" rel="noreferrer">{v}</a> : v}</dd>
            </div>
          ))}
      </dl>
      {detailed.sections.map((s, i) => (
        <section key={s.key} className="section">
          <h2>
            {i + 1}. {s.title}
          </h2>
          {s.paragraphs.map((p, j) => (
            <p key={j}>{p}</p>
          ))}
        </section>
      ))}
    </>
  );
}

/** The detailed summary needs a paid plan, so it is loaded with the user's token. */
export default function DetailedView({ docId, demoDetailed = null }: { docId: number; demoDetailed?: Detailed | null }) {
  const { user, ready } = useAuth();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);

  useEffect(() => {
    if (!ready || !user) return;
    api<DocumentDetail>(`/documents/${docId}`).then(setDoc).catch(() => setDoc(null));
  }, [docId, user, ready]);

  if (DEMO) {
    if (!demoDetailed) return null;
    return (
      <div>
        <h2 style={{ marginTop: 8 }}>Батафсил хулоса</h2>
        <p className="muted small">Демода батафсил хулоса ҳамма учун очиқ; платформада у пулли тарифларда очилади.</p>
        <DetailedBody detailed={demoDetailed} />
      </div>
    );
  }
  if (!ready) return null;
  if (doc?.detailed) {
    return (
      <div>
        <div className="row" style={{ marginTop: 8 }}>
          <h2 style={{ margin: 0 }}>Батафсил хулоса</h2>
          <span className="spacer" />
          {isEditor(user) && doc.summary_id && (
            <Link className="btn ghost sm" href={`/admin/xulosa/${doc.summary_id}`}>Таҳрирлаш</Link>
          )}
        </div>
        <DetailedBody detailed={doc.detailed} />
      </div>
    );
  }
  return (
    <div className="card lock">
      <h2>Батафсил хулоса</h2>
      <p className="muted">
        Паспорт ва 9 бўлимли батафсил хулоса: мажбуриятлар, хавфлар, нима қилиш керак, GR учун имконият.
      </p>
      {user ? (
        <p>«Профессионал» ёки «Корпоратив» тарифида очилади. Тарифни улаш учун администраторга мурожаат қилинг.</p>
      ) : (
        <Link className="btn" href={`/kirish?next=/hujjat/${docId}`}>Кириш</Link>
      )}
    </div>
  );
}
