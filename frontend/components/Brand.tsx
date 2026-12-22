import Link from "next/link";

export default function Brand({ tagline = true, href = "/" }: { tagline?: boolean; href?: string }) {
  return (
    <Link href={href} className="brand" aria-label="NormaMonitor, бош саҳифа">
      <span className="brand-mark" aria-hidden>N</span>
      <span className="brand-name">
        NormaMonitor
        {tagline && <small>Ҳуқуқий таҳлил. Бизнес учун.</small>}
      </span>
    </Link>
  );
}
