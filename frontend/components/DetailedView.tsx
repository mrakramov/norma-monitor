"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { isEditor, useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import { PASSPORT_LABELS } from "@/lib/format";
import type { Detailed, DocumentDetail, Route } from "@/lib/types";

/** The detailed summary as a sheet of paper with a margin: section numbers sit in the margin. */
export function DetailedBody({ detailed, route, editHref }: { detailed: Detailed; route: Route; editHref?: string }) {
  return (
    <article className="paper">
      <header className="paper-head">
        <div className="row">
          <h2>Батафсил хулоса</h2>
          <span className="spacer" />
          {editHref && <Link className="btn sub sm" href={editHref}>Таҳрирлаш</Link>}
        </div>
        <p>{route === "DRAFT" ? "НҲҲ лойиҳаси · паспорт ва 9 бўлим" : "Қабул қилинган НҲҲ · паспорт ва 9 бўлим"}</p>
      </header>
      <dl className="passport">
        {Object.entries(detailed.passport)
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k} style={{ display: "contents" }}>
              <dt>{PASSPORT_LABELS[k] || k}</dt>
              <dd>
                {v.startsWith("http") ? (
                  <a href={v} target="_blank" rel="noreferrer">{v.replace(/^https?:\/\//, "")}</a>
                ) : (
                  v
                )}
              </dd>
            </div>
          ))}
      </dl>
      {detailed.sections.map((s, i) => (
        <section key={s.key}>
          <h3>
            <span className="no">{i + 1}</span>
            {s.title}
          </h3>
          {s.paragraphs.map((p, j) => (
            <p key={j}>{p}</p>
          ))}
        </section>
      ))}
    </article>
  );
}

export default function DetailedView({ docId, route, demoDetailed = null }: { docId: number; route: Route; demoDetailed?: Detailed | null }) {
  const { user, ready } = useAuth();
  const [doc, setDoc] = useState<DocumentDetail | null>(null);

  useEffect(() => {
    if (DEMO || !ready || !user) return;
    api<DocumentDetail>(`/documents/${docId}`).then(setDoc).catch(() => setDoc(null));
  }, [docId, user, ready]);

  if (DEMO) {
    if (!demoDetailed) return null;
    return (
      <>
        <p className="muted small" style={{ margin: "28px 0 10px" }}>
          Демода батафсил хулоса ҳамма учун очиқ; платформада у «Профессионал» ва «Корпоратив» тарифларида очилади.
        </p>
        <DetailedBody detailed={demoDetailed} route={route} />
      </>
    );
  }
  if (!ready) return null;
  if (doc?.detailed) {
    return (
      <DetailedBody
        detailed={doc.detailed}
        route={route}
        editHref={isEditor(user) && doc.summary_id ? `/admin/xulosa/${doc.summary_id}` : undefined}
      />
    );
  }
  return (
    <section className="card lock">
      <h2>Батафсил хулоса</h2>
      <p className="muted" style={{ maxWidth: "52ch", margin: "0 auto 18px" }}>
        Паспорт ва тўққиз бўлим: ҳуқуқий оқибатлар, мажбуриятлар, хавфлар, GR позицияси ва аниқ ҳаракатлар.
        «Профессионал» ва «Корпоратив» тарифларида очилади.
      </p>
      {user ? (
        <p className="small muted">Тарифни улаш учун администраторга мурожаат қилинг.</p>
      ) : (
        <Link className="btn" href={`/kirish?next=/hujjat/${docId}`}>Кириш</Link>
      )}
    </section>
  );
}
