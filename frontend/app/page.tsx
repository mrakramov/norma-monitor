import Link from "next/link";
import DemoHome from "@/components/DemoHome";
import DocCard from "@/components/DocCard";
import { DEMO } from "@/lib/demo";
import { serverGet } from "@/lib/server";
import type { DocumentCard, Page, Sector } from "@/lib/types";

type Search = { route?: string; q?: string; sector?: string; page?: string };

export default async function Home({ searchParams }: { searchParams: Promise<Search> }) {
  if (DEMO) return <DemoHome />;
  const sp = await searchParams;
  const route = sp.route === "ADOPTED" || sp.route === "DRAFT" ? sp.route : "";
  const page = Math.max(1, Number(sp.page) || 1);
  const params = new URLSearchParams({ page: String(page), page_size: "20" });
  if (route) params.set("route", route);
  if (sp.q) params.set("q", sp.q);
  if (sp.sector) params.set("sector", sp.sector);

  const [data, sectors] = await Promise.all([
    serverGet<Page<DocumentCard>>(`/documents?${params}`),
    serverGet<Sector[]>("/sectors"),
  ]);

  const link = (over: Partial<Search>) => {
    const p = new URLSearchParams();
    const merged = { route, q: sp.q, sector: sp.sector, ...over };
    Object.entries(merged).forEach(([k, v]) => v && p.set(k, String(v)));
    const s = p.toString();
    return s ? `/?${s}` : "/";
  };
  const pages = data ? Math.ceil(data.total / data.page_size) : 0;

  return (
    <div className="wrap">
      <section className="hero">
        <h1>Қонунчиликдаги ўзгаришлар, бизнес тилида</h1>
        <p>
          Қабул қилинган норматив-ҳуқуқий ҳужжатлар ва жамоатчилик муҳокамасидаги лойиҳалар бўйича қисқа ва батафсил
          хулосалар: нима ўзгарди, кимга тегишли, қачондан ва нима қилиш керак.
        </p>
      </section>

      <form className="row" action="/" method="get" style={{ marginBottom: 16 }}>
        {route && <input type="hidden" name="route" value={route} />}
        <input name="q" defaultValue={sp.q || ""} placeholder="Қидириш: масалан, «давлат харидлари» ёки «soliq»" style={{ flex: "1 1 320px" }} />
        <select name="sector" defaultValue={sp.sector || ""} style={{ flex: "0 1 260px" }} aria-label="Соҳа">
          <option value="">Барча соҳалар</option>
          {sectors?.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
        <button className="btn" type="submit">Қидириш</button>
      </form>

      <nav className="tabs" aria-label="Ҳужжат тури">
        <Link className={`tab ${route === "" ? "active" : ""}`} href={link({ route: "", page: undefined })}>Барчаси</Link>
        <Link className={`tab ${route === "ADOPTED" ? "active" : ""}`} href={link({ route: "ADOPTED", page: undefined })}>Қабул қилинган НҲҲ</Link>
        <Link className={`tab ${route === "DRAFT" ? "active" : ""}`} href={link({ route: "DRAFT", page: undefined })}>НҲҲ лойиҳалари</Link>
      </nav>

      {!data ? (
        <div className="notice error">Сервер билан алоқа йўқ. Backend ишга туширилганини текширинг.</div>
      ) : data.items.length === 0 ? (
        <div className="notice info">Ҳозирча бу филтр бўйича хулоса йўқ.</div>
      ) : (
        <>
          <p className="muted small">Жами: {data.total}</p>
          <div className="list">
            {data.items.map((d) => (
              <DocCard key={d.id} doc={d} />
            ))}
          </div>
          {pages > 1 && (
            <div className="row" style={{ marginTop: 20 }}>
              {page > 1 && <Link className="btn ghost sm" href={link({ page: String(page - 1) })}>Олдинги</Link>}
              <span className="muted small">{page} / {pages}</span>
              {page < pages && <Link className="btn ghost sm" href={link({ page: String(page + 1) })}>Кейинги</Link>}
            </div>
          )}
        </>
      )}
    </div>
  );
}
