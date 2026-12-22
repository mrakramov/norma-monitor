import Link from "next/link";
import { Story } from "@/components/DocCard";
import { IconArrowRight } from "@/components/Icons";
import { DEMO } from "@/lib/demo";
import { shortDate } from "@/lib/format";
import { getDocument, getLatest } from "@/lib/server";

const BEFORE_AFTER = [
  ["Янги ҳужжат ҳақида ҳамкасбдан ёки тасодифан эшитасиз.", "Соҳангизга тегишли ҳар бир лойиҳа ва ҳужжат лентангизда туради."],
  ["Ўнлаб саҳифа матндан сизга тегишли бандни ўзингиз қидирасиз.", "Кимга тегишли, нима ўзгаради ва қачондан кучга киради: бир саҳифали хулосада."],
  ["Муҳокама муддати ўтгач хабар топасиз, таклиф беришга кеч бўлади.", "Лойиҳа бўйича фикр билдиришга неча кун қолгани кўриниб туради."],
  ["Саволга жавобни юрист билан ёзишмада кутасиз.", "Ёрдамчи расмий манбадан, банд рақами билан дарҳол жавоб беради."],
];

const STEPS = [
  ["Манба кузатилади", "Қабул қилинган ҳужжатлар ва жамоатчилик муҳокамасига чиқарилган лойиҳалар битта оқимга йиғилади."],
  ["Соҳангизга ажратилади", "Ҳужжат фаолият соҳаси бўйича белгиланади. Сиз фақат ўзингизга тегишлисини кўрасиз."],
  ["Хулоса тайёрланади ва текширилади", "Расмий матн асосида сунъий интеллект хулоса ёзади ва уни нашрдан олдин юрист-муҳаррир текширади."],
  ["Сиз ҳаракат қиласиз", "Нима қилиш кераклиги аниқ айтилади; лойиҳа бўйича муддат тугамасдан таклиф беришга улгурасиз."],
];

export default async function Home() {
  const [adopted, drafts] = await Promise.all([getLatest(4, "ADOPTED"), getLatest(4, "DRAFT")]);
  const featuredCard = adopted?.[0] ?? drafts?.[0];
  const featured = featuredCard ? await getDocument(featuredCard.id) : null;
  const offline = adopted === null && drafts === null;
  const draft = featured?.route === "DRAFT";

  return (
    <>
      <div className="wrap">
        <section className="hero">
          <div>
            <h1>Янги ҳужжат чиқди. Сизга тегишлими, қачондан ва нима қилиш керак?</h1>
            <p className="hero-lead">
              NormaMonitor қабул қилинган ҳужжатлар ва муҳокамадаги лойиҳаларни юрист тилидан бизнес тилига ўгиради:
              кимга тегишли, нима ўзгаради, қайси муддатгача нима қилиш керак.
            </p>
            <div className="row">
              <Link className="btn lg" href="/hujjatlar">
                Хулосаларни кўриш <IconArrowRight />
              </Link>
              <Link className="btn sub lg" href={DEMO ? "/#qanday" : "/royxat"}>
                {DEMO ? "Қандай ишлайди" : "Бепул бошлаш"}
              </Link>
            </div>
            <ul className="legend">
              <li className="d"><i /> Лойиҳа: ҳали қонун эмас</li>
              <li><i /> Қабул қилинган ҳужжат</li>
            </ul>
          </div>

          {featured?.short ? (
            <article className={`sheet ${draft ? "draft" : ""}`} aria-label="Сўнгги таҳлил">
              <div className="sheet-stamp">{draft ? "Лойиҳа" : "Қабул қилинган"}</div>
              <div className="sheet-top">
                <span>Сўнгги таҳлил · {featured.kind} {featured.number}</span>
                <span className="num">{shortDate(featured.doc_date)}</span>
              </div>
              <h2>
                <Link href={`/hujjat/${featured.id}`}>{featured.short.headline}</Link>
              </h2>
              <dl className="sheet-notes">
                {featured.short.answers.slice(0, 3).map((a) => (
                  <div key={a.question}>
                    <dt>{a.question}</dt>
                    <dd>{a.answer}</dd>
                  </div>
                ))}
              </dl>
              <div className="sheet-foot">
                <Link className="text-link" href={`/hujjat/${featured.id}`}>Тўлиқ хулосани ўқиш</Link>
              </div>
            </article>
          ) : (
            <div className="sheet">
              <p className="serif" style={{ fontSize: 20 }}>
                {offline ? "Сервер билан алоқа йўқ. Backend ишга туширилганини текширинг." : "Ҳозирча эълон қилинган хулоса йўқ."}
              </p>
            </div>
          )}
        </section>
      </div>

      <section className="section" style={{ paddingTop: 8 }}>
        <div className="wrap">
          <div className="sec-head">
            <div>
              <h2>Сўнгги хулосалар</h2>
              <p>Қабул қилинган ҳужжатлар ва фикр билдириш мумкин бўлган лойиҳалар.</p>
            </div>
            <Link className="btn sub" href="/hujjatlar">Барчаси <IconArrowRight /></Link>
          </div>
          <div className="home-grid">
            <div>
              <div className="col-head">
                <h3>Қабул қилинган ҳужжатлар</h3>
                <Link href="/hujjatlar?route=ADOPTED" className="small">Барчаси</Link>
              </div>
              {(adopted ?? []).map((d) => <Story key={d.id} doc={d} />)}
            </div>
            <div>
              <div className="col-head">
                <h3>Муҳокамадаги лойиҳалар</h3>
                <Link href="/hujjatlar?route=DRAFT" className="small">Барчаси</Link>
              </div>
              {(drafts ?? []).map((d) => <Story key={d.id} doc={d} />)}
            </div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="wrap">
          <div className="night">
            <h2>Ҳужжат чиққандан кейин нима ўзгаради</h2>
            <div className="compare">
              <div className="h">Ҳозир</div>
              <div className="h now">NormaMonitor билан</div>
              {BEFORE_AFTER.map(([before, after]) => (
                <div key={before} style={{ display: "contents" }}>
                  <div className="before">{before}</div>
                  <div className="after">{after}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="section" id="qanday">
        <div className="wrap">
          <div className="sec-head">
            <div>
              <h2>Қандай ишлайди</h2>
              <p>Ҳужжат эълон қилингандан сизнинг иш режангизгача тўрт қадам.</p>
            </div>
          </div>
          <div className="steps">
            {STEPS.map(([title, text], i) => (
              <div className="step" key={title}>
                <div className="n">{i + 1}</div>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section" style={{ paddingTop: 0 }}>
        <div className="wrap">
          <div className="cta">
            <div>
              <h2>Ўз соҳангиз бўйича ўзгаришларни биринчи бўлиб билинг</h2>
              <p>Соҳани танланг: лента, савол-жавоб ёрдамчиси ва муддат эслатмалари шу соҳага мосланади.</p>
            </div>
            <Link className="btn lg" href={DEMO ? "/hujjatlar" : "/royxat"}>
              {DEMO ? "Хулосаларни кўриш" : "Рўйхатдан ўтиш"}
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
