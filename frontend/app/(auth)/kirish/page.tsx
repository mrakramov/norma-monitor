"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import AuthFrame from "@/components/AuthFrame";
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
    <div className="auth-card">
      <h2>Платформага кириш</h2>
      <p className="lead">Ҳисобингизнинг электрон почта манзили ва паролини киритинг.</p>
      <form onSubmit={submit}>
        <div>
          <label htmlFor="email">Электрон почта</label>
          <input id="email" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label htmlFor="password">Парол</label>
          <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        {error && <div className="notice error">{error}</div>}
        <button className="btn block lg" disabled={busy}>{busy ? "Кутинг…" : "Кириш"}</button>
        <div className="auth-links">
          <Link href="/">Сайтга қайтиш</Link>
          <Link href="/royxat">Рўйхатдан ўтиш</Link>
        </div>
      </form>
    </div>
  );
}

export default function LoginPage() {
  if (DEMO) return <DemoNotice what="Платформага кириш" />;
  return (
    <AuthFrame>
      <Suspense>
        <LoginForm />
      </Suspense>
    </AuthFrame>
  );
}
