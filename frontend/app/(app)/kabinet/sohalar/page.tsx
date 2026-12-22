"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import RequireAuth from "@/components/RequireAuth";
import { api, put } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Sector, User } from "@/lib/types";

function SectorPicker() {
  const { user, setUser } = useAuth();
  const router = useRouter();
  const [all, setAll] = useState<Sector[]>([]);
  const [picked, setPicked] = useState<number[]>(user?.sectors.map((s) => s.id) ?? []);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const limit = user?.sector_limit ?? 1;

  useEffect(() => {
    api<Sector[]>("/sectors").then(setAll).catch(() => setAll([]));
  }, []);

  function toggle(id: number) {
    setError("");
    if (picked.includes(id)) setPicked(picked.filter((x) => x !== id));
    else if (limit === 1) setPicked([id]);
    else if (picked.length < limit) setPicked([...picked, id]);
    else setError(`Тарифингиз бўйича ${limit} тагача соҳа танлаш мумкин.`);
  }

  async function save() {
    setBusy(true);
    try {
      setUser(await put<User>("/me/sectors", { sector_ids: picked }));
      router.push("/kabinet");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="stack">
      <h1 className="page-h">Соҳаларингизни танланг</h1>
      <p className="page-sub">
        Лента ва ёрдамчи шу соҳалар бўйича янги ҳужжатларни биринчи кўрсатади. Тарифингиз бўйича {limit} тагача соҳа.
      </p>
      <div className="sector-pick">
        {all.map((s) => (
          <label key={s.id} className={picked.includes(s.id) ? "on" : ""}>
            <input type="checkbox" checked={picked.includes(s.id)} onChange={() => toggle(s.id)} />
            <span>
              <strong style={{ display: "block", marginBottom: 2 }}>{s.name}</strong>
              <span className="muted small">{s.description}</span>
            </span>
          </label>
        ))}
      </div>
      {error && <div className="notice error">{error}</div>}
      <div className="row">
        <button className="btn lg" onClick={save} disabled={busy}>Сақлаш</button>
        <span className="muted small">Танланди: {picked.length} / {limit}</span>
      </div>
    </div>
  );
}

export default function SectorsPage() {
  return (
    <RequireAuth>
      <SectorPicker />
    </RequireAuth>
  );
}
