import Link from "next/link";
import { daysLeft, ROUTE_LABEL, shortDate, uzDate } from "@/lib/format";
import type { DocumentCard } from "@/lib/types";

export function RouteBadge({ route }: { route: "ADOPTED" | "DRAFT" }) {
  return <span className={`route ${route === "DRAFT" ? "draft" : ""}`}>{route === "DRAFT" ? "Лойиҳа" : "Қабул қилинган"}</span>;
}

export function DeadlineBadge({ end }: { end: string | null }) {
  const left = daysLeft(end);
  if (left === null) return null;
  if (left < 0) return <span className="badge b-muted">Муҳокама тугаган</span>;
  return (
    <span className={`badge ${left <= 3 ? "b-stop" : "b-warn"}`}>
      {left === 0 ? "Фикр билдиришнинг охирги куни" : `Фикр билдириш учун ${left} кун қолди`}
    </span>
  );
}

const kindLabel = (d: DocumentCard) =>
  d.route === "DRAFT" ? d.kind || "Лойиҳа" : [d.kind, d.number].filter(Boolean).join(", ");

/** Card in the grid of the list page (like the prototype's "Реал ҳужжатлар"). */
export default function DocCard({ doc, href }: { doc: DocumentCard; href?: string }) {
  const draft = doc.route === "DRAFT";
  return (
    <Link href={href ?? `/hujjat/${doc.id}`} className={`doc-card ${draft ? "draft" : "adopted"}`}>
      <div>
        <span className={`kind-pill ${draft ? "draft" : ""}`}>{kindLabel(doc)}</span>
      </div>
      <h3>{doc.headline || doc.title}</h3>
      {doc.excerpt && <p className="clamp-4">{doc.excerpt}</p>}
      <div className="foot">
        <span>{doc.sectors.map((s) => s.name).join(", ")}</span>
        {draft ? (
          <span>Муҳокама: {doc.discussion_end ? `${shortDate(doc.doc_date)} – ${shortDate(doc.discussion_end)}` : shortDate(doc.doc_date)}</span>
        ) : (
          <span>{uzDate(doc.doc_date)}</span>
        )}
      </div>
    </Link>
  );
}

/** Row in a news column: a line on the left shows draft (dashed) or adopted (solid). */
export function Story({ doc, href }: { doc: DocumentCard; href?: string }) {
  const draft = doc.route === "DRAFT";
  return (
    <Link href={href ?? `/hujjat/${doc.id}`} className={`story ${draft ? "draft" : ""}`}>
      <div className="meta">
        <RouteBadge route={doc.route} />
        <span>{kindLabel(doc)}</span>
        <span className="num">{shortDate(doc.doc_date)}</span>
      </div>
      <h4>{doc.headline || doc.title}</h4>
      {draft && doc.discussion_end ? (
        <div style={{ marginTop: 8 }}>
          <DeadlineBadge end={doc.discussion_end} />
        </div>
      ) : (
        doc.excerpt && <p className="clamp-2">{doc.excerpt}</p>
      )}
    </Link>
  );
}

export { ROUTE_LABEL };
