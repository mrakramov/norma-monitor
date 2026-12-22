"use client";

import { useEffect, useState } from "react";
import { api, put } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Sector, User } from "@/lib/types";

/** Pick the sectors a user follows (limited by plan). Used by the cabinet and the Mini App. */
export default function SectorPicker({ onSaved, saveLabel = "Сақлаш" }: { onSaved?: (u: User) => void; saveLabel?: string }) {
  const { user, setUser } = useAuth();
  const [all, setAll] = useState<Sector[]>([]);
  const [picked, setPicked] = useState<number[]>(user?.sectors.map((s) => s.id) ?? []);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const limit = user?.sector_limit ?? 1;

  useEffect(() => {
    api<Sector[]>("/sectors").then(setAll).catch(() => setAll([]));
  }, []);
  useEffect(() => {
    if (user) setPicked(user.sectors.map((s) => s.id));
  }, [user]);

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
      const u = await put<User>("/me/sectors", { sector_ids: picked });
      setUser(u);
      onSaved?.(u);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="stack">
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
        <button className="btn lg" onClick={save} disabled={busy}>{saveLabel}</button>
        <span className="muted small">Танланди: {picked.length} / {limit}</span>
      </div>
    </div>
  );
}
