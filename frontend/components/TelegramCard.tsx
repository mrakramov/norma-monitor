"use client";

import { useState } from "react";
import { IconCopy } from "./Icons";

/** The Telegram post (server-rendered HTML with only <b> and <a>), with a copy button. */
export default function TelegramCard({ html }: { html: string }) {
  const [copied, setCopied] = useState(false);
  const [open, setOpen] = useState(false);

  async function copy() {
    const text = html.replace(/<a href="([^"]+)">([^<]*)<\/a>/g, "$2 ($1)").replace(/<[^>]+>/g, "");
    const plain = new DOMParser().parseFromString(text, "text/html").documentElement.textContent ?? text;
    try {
      await navigator.clipboard.writeText(plain);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* clipboard blocked: the text stays visible for manual copy */
    }
  }

  return (
    <section className="tg" aria-labelledby="tg-h">
      <div className="row">
        <h2 id="tg-h" className="card-h" style={{ margin: 0 }}>Telegram учун пост</h2>
        <span className="spacer" />
        <button type="button" className="btn sub sm" onClick={() => setOpen(!open)} aria-expanded={open}>
          {open ? "Яшириш" : "Кўриш"}
        </button>
        <button type="button" className="btn sm" onClick={copy}>
          <IconCopy /> {copied ? "Нусхаланди" : "Матнни нусхалаш"}
        </button>
      </div>
      {open && <div className="tg-bubble" style={{ marginTop: 16 }} dangerouslySetInnerHTML={{ __html: html }} />}
    </section>
  );
}
