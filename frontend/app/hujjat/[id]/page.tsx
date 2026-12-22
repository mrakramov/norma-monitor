import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { DeadlineBadge, RouteBadge } from "@/components/DocCard";
import DetailedView from "@/components/DetailedView";
import { uzDate } from "@/lib/format";
import { DEMO } from "@/lib/demo";
import { demoDocuments } from "@/lib/demo-server";
import { getDocument } from "@/lib/server";

// Demo build: every page is pre-rendered. Server build: rendered on request.
export async function generateStaticParams() {
  return DEMO ? demoDocuments().map((d) => ({ id: String(d.id) })) : [];
}

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const doc = await getDocument(Number(id));
  return { title: doc?.headline || doc?.title || "Ҳужжат" };
}

export default async function DocumentPage({ params }: Props) {
  const { id } = await params;
  const doc = await getDocument(Number(id));
  if (!doc) notFound();
  const short = doc.short;

  return (
    <div className="wrap narrow stack">
      <div className="doc-meta">
        <RouteBadge route={doc.route} />
        {doc.route === "DRAFT" && <DeadlineBadge end={doc.discussion_end} />}
        {doc.sectors.map((s) => (
          <span key={s.id} className="chip">{s.name}</span>
        ))}
      </div>
      <h1>{short?.headline || doc.title}</h1>
      <p className="muted">
        {doc.kind} {doc.number}
        {doc.doc_date ? `, ${uzDate(doc.doc_date)}` : ""}. {doc.title}
      </p>

      {short && (
        <section className="card" aria-labelledby="short-h">
          <h2 id="short-h">Қисқа хулоса</h2>
          <p className="muted small">{short.status_line}</p>
          <dl className="qa">
            {short.answers.map((a) => (
              <div key={a.question}>
                <dt>{a.question}</dt>
                <dd>{a.answer}</dd>
              </div>
            ))}
          </dl>
          <p className="small" style={{ marginTop: 14 }}>
            Расмий манба:{" "}
            <a href={doc.url} target="_blank" rel="noreferrer">
              {doc.url.replace(/^https?:\/\//, "")}
            </a>
          </p>
        </section>
      )}

      <DetailedView docId={doc.id} demoDetailed={DEMO ? doc.detailed : null} />

      {doc.ai_generated && (
        <div className="notice warn small">
          Хулоса сунъий интеллект ёрдамида тайёрланган. Бу расмий ҳуқуқий хулоса эмас.
        </div>
      )}
    </div>
  );
}
