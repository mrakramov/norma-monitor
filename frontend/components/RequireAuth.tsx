"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { isEditor, useAuth } from "@/lib/auth";

export default function RequireAuth({ children, editor = false }: { children: React.ReactNode; editor?: boolean }) {
  const { user, ready } = useAuth();
  const router = useRouter();
  const path = usePathname();

  useEffect(() => {
    if (ready && !user) router.replace(`/kirish?next=${encodeURIComponent(path)}`);
  }, [ready, user, router, path]);

  if (!ready || !user) return <div className="wrap muted">Юкланмоқда…</div>;
  if (editor && !isEditor(user)) {
    return <div className="wrap"><div className="notice error">Бу бўлим фақат муҳаррирлар учун.</div></div>;
  }
  return <>{children}</>;
}
