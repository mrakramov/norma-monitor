import type { Metadata } from "next";
import Header from "@/components/Header";
import { AuthProvider } from "@/lib/auth";
import { DEMO } from "@/lib/demo";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "NormaMonitor", template: "%s · NormaMonitor" },
  description: "Норматив-ҳуқуқий ҳужжатлар ва лойиҳалар бўйича бизнес учун хулосалар",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uz-Cyrl">
      <body>
        <AuthProvider>
          <Header />
          {DEMO && (
            <div className="notice warn small" style={{ borderRadius: 0, textAlign: "center" }}>
              Демо версия: 20 та реал ҳужжат бўйича хулосалар. Кабинет, савол-жавоб ва муҳаррир панели сервер ишга туширилганда ишлайди.
            </div>
          )}
          <main>{children}</main>
          <footer>
            <div className="wrap">
              Хулосалар сунъий интеллект ёрдамида тайёрланади ва муҳаррир текширувидан ўтади. Улар расмий ҳуқуқий
              хулоса эмас; қарор қабул қилишдан олдин ҳужжатнинг расмий матнини ўқинг.
            </div>
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
