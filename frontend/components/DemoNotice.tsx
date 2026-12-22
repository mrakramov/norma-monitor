import Link from "next/link";

/** Shown on pages that need the backend when the site runs as a static demo. */
export default function DemoNotice({ what }: { what: string }) {
  return (
    <div className="wrap narrow">
      <div className="card stack">
        <h1>{what}</h1>
        <p>
          Бу GitHub Pages'даги демо: унда сервер, маълумотлар базаси ва сунъий интеллект ишламайди. {what} тизим
          серверда ишга туширилганда очилади.
        </p>
        <p className="muted small">
          Демода 20 та реал ҳужжат бўйича қисқа ва батафсил хулосалар ҳамда қидирув ишлайди.
        </p>
        <div>
          <Link className="btn" href="/">Хулосаларга қайтиш</Link>
        </div>
      </div>
    </div>
  );
}
