import Link from "next/link";

export default function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="wrap">
        <div className="footer-grid">
          <div>
            <p style={{ font: "700 17px/1.2 var(--sans)", color: "var(--ink)", margin: "0 0 10px" }}>NormaMonitor</p>
            <p style={{ maxWidth: "44ch" }}>
              НҲҲ лойиҳалари ва қабул қилинган ҳужжатлар. Ҳуқуқий оқибат ва бизнесга таъсир, оддий тилда.
            </p>
          </div>
          <div>
            <Link href="/hujjatlar">Барча хулосалар</Link>
            <Link href="/hujjatlar?route=ADOPTED">Қабул қилинган ҳужжатлар</Link>
            <Link href="/hujjatlar?route=DRAFT">Муҳокамадаги лойиҳалар</Link>
          </div>
          <div>
            <Link href="/#qanday">Қандай ишлайди</Link>
            <Link href="/kirish">Платформага кириш</Link>
            <a href="https://github.com/mrakramov/norma-monitor" target="_blank" rel="noreferrer">GitHub</a>
          </div>
        </div>
        <div className="footer-fine">
          Мустақил платформа: Lex.uz ёки давлат ресурси эмас. Хулосалар сунъий интеллект ёрдамида тайёрланади; улар расмий
          ҳуқуқий хулоса эмас.
        </div>
      </div>
    </footer>
  );
}
