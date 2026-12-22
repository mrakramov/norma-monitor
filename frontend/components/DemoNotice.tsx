import Link from "next/link";
import AuthFrame from "./AuthFrame";

/** Pages that need the backend show this in the static GitHub Pages demo. */
export default function DemoNotice({ what }: { what: string }) {
  return (
    <AuthFrame>
      <div className="auth-card">
        <h2>{what}</h2>
        <p className="lead">
          Бу GitHub Pages&apos;даги демо: унда сервер, маълумотлар базаси ва сунъий интеллект ишламайди. Бу қисм тизим
          серверда ишга туширилганда очилади.
        </p>
        <div className="notice warn" style={{ marginBottom: 20 }}>
          Демода 20 та реал ҳужжат бўйича қисқа ва батафсил хулосалар ҳамда қидирув ишлайди.
        </div>
        <Link className="btn block lg" href="/hujjatlar">Хулосаларни кўриш</Link>
      </div>
    </AuthFrame>
  );
}
