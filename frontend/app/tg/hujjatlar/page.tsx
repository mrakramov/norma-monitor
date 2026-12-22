"use client";

import { Suspense } from "react";
import DocumentBrowser from "@/components/DocumentBrowser";

export default function TgDocuments() {
  return (
    <>
      <h1 className="tg-h">Барча хулосалар</h1>
      <Suspense fallback={<p className="muted">Юкланмоқда…</p>}>
        <DocumentBrowser docHref={(id) => `/tg/hujjat?id=${id}`} />
      </Suspense>
    </>
  );
}
