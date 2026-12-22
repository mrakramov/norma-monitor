"use client";

import AskBox from "@/components/AskBox";
import { useAuth } from "@/lib/auth";
import { DEMO } from "@/lib/demo";

export default function TgAsk() {
  const { user } = useAuth();
  if (DEMO || !user) {
    return (
      <>
        <h1 className="tg-h">Ёрдамчидан сўранг</h1>
        <div className="notice warn">
          {DEMO
            ? "Демода ёрдамчи ишламайди: у сервер ва сунъий интеллект ишга туширилганда очилади."
            : "Ёрдамчидан фойдаланиш учун иловани Telegram ичида очинг."}
        </div>
      </>
    );
  }
  return <AskBox docHref={(id) => `/tg/hujjat?id=${id}`} />;
}
