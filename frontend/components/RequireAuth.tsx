"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import DemoNotice from "@/components/DemoNotice";
import { isEditor, useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";

export default function RequireAuth({ children, editor = false }: { children: React.ReactNode; editor?: boolean }) {
  if (DEMO) return <DemoNotice what={editor ? "Муҳаррир панели" : "Шахсий кабинет"} />;
  return <Guard editor={editor}>{children}</Guard>;
}

function Guard({ children, editor }: { children: React.ReactNode; editor: boolean }) {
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
