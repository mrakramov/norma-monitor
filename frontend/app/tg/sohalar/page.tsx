"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import SectorPicker from "@/components/SectorPicker";
import { put } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import type { User } from "@/lib/types";

export default function TgSectors() {
  const { user, setUser } = useAuth();
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  if (DEMO || !user) {
    return (
      <>
        <h1 className="tg-h">Соҳалар ва хабарномалар</h1>
        <div className="notice warn">
          {DEMO ? "Демода соҳа танлаш ва хабарномалар ишламайди." : "Соҳа танлаш учун иловани Telegram ичида очинг."}
        </div>
      </>
    );
  }

  async function toggle(on: boolean) {
    setBusy(true);
    try {
      setUser(await put<User>("/me/notifications", { telegram: on }));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="tg-h">Соҳалар ва хабарномалар</h1>
      <div className="card" style={{ marginBottom: 16, padding: "16px 18px" }}>
        <label className="check" style={{ justifyContent: "space-between", width: "100%" }}>
          <span>
            <b style={{ display: "block" }}>Telegram хабарномалари</b>
            <span className="muted small">Соҳангизда янги ҳужжат ёки лойиҳа чиқса, бот хабар беради.</span>
          </span>
          <input type="checkbox" disabled={busy} checked={!!user.notify_telegram} onChange={(e) => toggle(e.target.checked)} />
        </label>
      </div>
      <p className="muted small">Тарифингиз бўйича {user.sector_limit} тагача соҳа танлаш мумкин.</p>
      <SectorPicker onSaved={() => router.push("/tg")} />
    </>
  );
}
