import type { Metadata } from "next";
import Header from "@/components/Header";
import { AuthProvider } from "@/lib/auth";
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
