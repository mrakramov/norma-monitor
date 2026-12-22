"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { DeadlineBadge, RouteBadge } from "@/components/DocCard";
import { DetailedBody } from "@/components/DetailedView";
import { useTg } from "@/components/TgProvider";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { BASE_PATH, DEMO } from "@/lib/demo";
import { uzDate } from "@/lib/format";
import { openExternal } from "@/lib/telegram";
import type { DocumentDetail } from "@/lib/types";

function Doc() {
  const id = Number(useSearchParams().get("id"));
  const router = useRouter();
  const { webApp, ready } = useTg();
  const { ready: authReady } = useAuth();
  const [doc, setDoc] = useState<DocumentDetail | null | undefined>(undefined);

  // Telegram's own back button returns to the list.
  useEffect(() => {
    if (!webApp) return;
    const back = () => router.back();
    webApp.BackButton.show();
    webApp.BackButton.onClick(back);
    return () => {
      webApp.BackButton.offClick(back);
      webApp.BackButton.hide();
    };
  }, [webApp, router]);

  useEffect(() => {
    if (!ready || !authReady || !id) return;
    (DEMO
      ? fetch(`${BASE_PATH}/demo/documents.json`).then((r) => r.json()).then((all: DocumentDetail[]) => all.find((d) => d.id === id) ?? null)
      : api<DocumentDetail>(`/documents/${id}`)
    )
      .then(setDoc)
      .catch(() => setDoc(null));
  }, [id, ready, authReady]);

  if (doc === undefined) return <p className="muted">Юкланмоқда…</p>;
  if (!doc) return <div className="empty">Ҳужжат топилмади.</div>;
  const draft = doc.route === "DRAFT";

  return (
    <div className="stack">
      <div className="meta">
        <RouteBadge route={doc.route} />
        <span>{[doc.kind, doc.number].filter(Boolean).join(", ")}</span>
      </div>
      {draft && <DeadlineBadge end={doc.discussion_end} />}
      <h1 className="tg-h" style={{ margin: 0 }}>{doc.short?.headline || doc.title}</h1>
      <p className="muted small" style={{ margin: 0 }}>
        {uzDate(doc.doc_date)} · {doc.title}
      </p>

      {doc.short && (
        <section className="decision">
          <p className="status">{doc.short.status_line}</p>
          <dl>
            {doc.short.answers.map((a) => (
              <div key={a.question}>
                <dt>{a.question}</dt>
                <dd>{a.answer}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}

      {doc.url && (
        <button className="btn sub block" onClick={() => openExternal(doc.url)}>
          Расмий матнни очиш
        </button>
      )}

      {doc.detailed ? (
        <DetailedBody detailed={doc.detailed} route={doc.route} />
      ) : (
        <div className="card lock">
          <h2>Батафсил хулоса</h2>
          <p className="muted small">«Профессионал» ва «Корпоратив» тарифларида очилади.</p>
        </div>
      )}
      <p className="muted small">Хулоса сунъий интеллект ёрдамида тайёрланган; бу расмий ҳуқуқий хулоса эмас.</p>
    </div>
  );
}

export default function TgDocument() {
  return (
    <Suspense fallback={<p className="muted">Юкланмоқда…</p>}>
      <Doc />
    </Suspense>
  );
}
