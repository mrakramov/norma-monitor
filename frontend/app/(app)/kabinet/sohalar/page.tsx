"use client";

import { useRouter } from "next/navigation";
import RequireAuth from "@/components/RequireAuth";
import SectorPicker from "@/components/SectorPicker";
import { useAuth } from "@/lib/auth";

function Sectors() {
  const router = useRouter();
  const { user } = useAuth();
  return (
    <>
      <h1 className="page-h">Соҳаларингизни танланг</h1>
      <p className="page-sub">
        Лента ва ёрдамчи шу соҳалар бўйича янги ҳужжатларни биринчи кўрсатади. Тарифингиз бўйича {user?.sector_limit ?? 1} тагача
        соҳа.
      </p>
      <SectorPicker onSaved={() => router.push("/kabinet")} />
    </>
  );
}

export default function SectorsPage() {
  return (
    <RequireAuth>
      <Sectors />
    </RequireAuth>
  );
}
