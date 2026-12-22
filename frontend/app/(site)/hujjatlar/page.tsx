import type { Metadata } from "next";
import { Suspense } from "react";
import DocumentBrowser from "@/components/DocumentBrowser";

export const metadata: Metadata = { title: "Хулосалар" };

export default function DocumentsPage() {
  return (
    <div className="wrap">
      <section className="page-heading">
        <h1>Охирги ҳужжатлар ва лойиҳалар бўйича хулосалар</h1>
        <p>
          Қабул қилинган ҳужжатлар ва жамоатчилик муҳокамасидаги лойиҳалар. Қисқа хулоса ҳамма учун очиқ, батафсил хулоса
          обунада.
        </p>
      </section>
      <Suspense fallback={<p className="muted">Юкланмоқда…</p>}>
        <DocumentBrowser />
      </Suspense>
    </div>
  );
}
