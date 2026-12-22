import Link from "next/link";
import { daysLeft, ROUTE_LABEL, uzDate } from "@/lib/format";
import type { DocumentCard } from "@/lib/types";

export function RouteBadge({ route }: { route: "ADOPTED" | "DRAFT" }) {
  return <span className={`badge ${route === "DRAFT" ? "badge-draft" : "badge-adopted"}`}>{ROUTE_LABEL[route]}</span>;
}

export function DeadlineBadge({ end }: { end: string | null }) {
  const left = daysLeft(end);
  if (left === null) return null;
  if (left < 0) return <span className="badge badge-muted">Муҳокама тугаган</span>;
  return (
    <span className={`badge ${left <= 3 ? "badge-stop" : "badge-warn"}`}>
      Фикр билдириш: {left === 0 ? "бугун охирги кун" : `${left} кун қолди`}
    </span>
  );
}

export default function DocCard({ doc }: { doc: DocumentCard }) {
  return (
    <article className="card doc-card">
      <div className="doc-meta">
        <RouteBadge route={doc.route} />
        {doc.route === "DRAFT" && <DeadlineBadge end={doc.discussion_end} />}
        <span className="muted small">
          {doc.kind} {doc.number}
          {doc.doc_date ? ` · ${uzDate(doc.doc_date)}` : ""}
        </span>
      </div>
      <h3 className="doc-title">
        <Link href={`/hujjat/${doc.id}`}>{doc.headline || doc.title}</Link>
      </h3>
      {doc.headline && <p className="muted small clamp-2">{doc.title}</p>}
      <div className="chips">
        {doc.sectors.map((s) => (
          <span key={s.id} className="chip">{s.name}</span>
        ))}
      </div>
    </article>
  );
}
