"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import AuthFrame from "@/components/AuthFrame";
import DemoNotice from "@/components/DemoNotice";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";

export default function RegisterPage() {
  if (DEMO) return <DemoNotice what="Рўйхатдан ўтиш" />;
  return (
    <AuthFrame>
      <RegisterForm />
    </AuthFrame>
  );
}

function RegisterForm() {
  const { register } = useAuth();
  const router = useRouter();
  const [form, setForm] = useState({ email: "", password: "", full_name: "", organization: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await register(form);
      router.push("/kabinet/sohalar");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card">
      <h2>Рўйхатдан ўтиш</h2>
      <p className="lead">Бепул тарифда қисқа хулосалар, битта соҳа бўйича лента ва кунига 5 та савол.</p>
      <form onSubmit={submit}>
        <div>
          <label htmlFor="full_name">Исм-шарифингиз</label>
          <input id="full_name" value={form.full_name} onChange={set("full_name")} autoComplete="name" />
        </div>
        <div>
          <label htmlFor="organization">Ташкилот</label>
          <input id="organization" value={form.organization} onChange={set("organization")} autoComplete="organization" />
        </div>
        <div>
          <label htmlFor="email">Электрон почта</label>
          <input id="email" type="email" required value={form.email} onChange={set("email")} autoComplete="email" />
        </div>
        <div>
          <label htmlFor="password">Парол (камида 8 белги)</label>
          <input id="password" type="password" required minLength={8} value={form.password} onChange={set("password")} autoComplete="new-password" />
        </div>
        {error && <div className="notice error">{error}</div>}
        <button className="btn block lg" disabled={busy}>{busy ? "Кутинг…" : "Рўйхатдан ўтиш"}</button>
        <div className="auth-links">
          <span className="muted">Ҳисобингиз борми?</span>
          <Link href="/kirish">Кириш</Link>
        </div>
      </form>
    </div>
  );
}
