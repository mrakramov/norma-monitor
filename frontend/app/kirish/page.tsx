"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import DemoNotice from "@/components/DemoNotice";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";

function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const next = useSearchParams().get("next") || "/kabinet";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(email, password);
      router.push(next.startsWith("/") ? next : "/kabinet");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h1>Кириш</h1>
      <div className="field">
        <label htmlFor="email">Электрон почта</label>
        <input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="password">Парол</label>
        <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
      </div>
      {error && <div className="notice error" style={{ marginTop: 14 }}>{error}</div>}
      <div className="row" style={{ marginTop: 18 }}>
        <button className="btn" disabled={busy}>{busy ? "Кутинг…" : "Кириш"}</button>
        <span className="muted small">
          Ҳисобингиз йўқми? <Link href="/royxat">Рўйхатдан ўтинг</Link>
        </span>
      </div>
    </form>
  );
}

export default function LoginPage() {
  if (DEMO) return <DemoNotice what="Кириш" />;
  return (
    <div className="wrap" style={{ maxWidth: 440 }}>
      <Suspense>
        <LoginForm />
      </Suspense>
    </div>
  );
}
