import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { DeadlineBadge, RouteBadge } from "@/components/DocCard";
import DetailedView from "@/components/DetailedView";
import { IconArrowLeft } from "@/components/Icons";
import TelegramCard from "@/components/TelegramCard";
import { DEMO } from "@/lib/demo";
import { demoDocuments } from "@/lib/demo-server";
import { uzDate } from "@/lib/format";
import { getDocument } from "@/lib/server";

// Demo build: every page is pre-rendered. Server build: rendered on request.
export async function generateStaticParams() {
  return DEMO ? demoDocuments().map((d) => ({ id: String(d.id) })) : [];
}

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const doc = await getDocument(Number(id));
  return { title: doc?.headline || doc?.title || "Ҳужжат", description: doc?.excerpt || undefined };
}

export default async function DocumentPage({ params }: Props) {
  const { id } = await params;
  const doc = await getDocument(Number(id));
  if (!doc) notFound();
  const short = doc.short;
  const draft = doc.route === "DRAFT";

  const facts: [string, React.ReactNode, boolean?][] = [
    ["Ҳужжат тури", doc.kind || "—"],
    [draft ? "Рақами ва эълон санаси" : "Рақами ва санаси", [doc.number, uzDate(doc.doc_date)].filter(Boolean).join(", ") || "—"],
    [draft ? "Ишлаб чиқувчи" : "Қабул қилган орган", doc.authority || "—"],
    ["Соҳа", doc.sectors.map((s) => s.name).join(", ") || "—"],
    draft
      ? ["Муҳокама муддати", doc.discussion_end ? `${uzDate(doc.discussion_start || doc.doc_date)} – ${uzDate(doc.discussion_end)}` : "—"]
      : ["Кучга кириш", doc.effective_text || "—"],
    ["Ўқилган ҳажм", doc.scope_read || "—"],
    [
      "Расмий манба",
      doc.url ? (
        <a href={doc.url} target="_blank" rel="noreferrer">
          {doc.url.replace(/^https?:\/\//, "")}
        </a>
      ) : (
        "—"
      ),
      true,
    ],
  ];

  return (
    <div className="wrap doc-page">
      <Link href={draft ? "/hujjatlar?route=DRAFT" : "/hujjatlar?route=ADOPTED"} className="back-link">
        <IconArrowLeft /> {draft ? "Лойиҳаларга қайтиш" : "Ҳужжатларга қайтиш"}
      </Link>
      <div className="meta">
        <RouteBadge route={doc.route} />
        <span>{[doc.kind, doc.number].filter(Boolean).join(", ")}</span>
        {draft && <DeadlineBadge end={doc.discussion_end} />}
      </div>
      <h1>{short?.headline || doc.title}</h1>
      <p className="doc-sub">{doc.title}</p>

      <div className="stack">
        <div className="notice info">
          <b>{doc.ai_generated ? "Сунъий интеллект ёрдамида тайёрланган." : "Муҳаррир текширган."}</b> Хулоса расмий
          манбадаги матн асосида ёзилган. Бу расмий ҳуқуқий хулоса эмас; қарор қабул қилишдан олдин расмий матн билан
          солиштиринг.
        </div>

        <dl className="kv">
          {facts.map(([k, v, full]) => (
            <div key={k} className={full ? "full" : undefined}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>

        {short && (
          <section className="decision" aria-labelledby="short-h">
            <h2 id="short-h" className="card-h">Қарор учун қисқа хулоса</h2>
            <p className="status">{short.status_line}</p>
            <dl>
              {short.answers.map((a) => (
                <div key={a.question}>
                  <dt>{a.question}</dt>
                  <dd>{a.answer}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}

        {doc.telegram_text && <TelegramCard html={doc.telegram_text} />}

        <DetailedView docId={doc.id} route={doc.route} demoDetailed={DEMO ? doc.detailed : null} />
      </div>
    </div>
  );
}
