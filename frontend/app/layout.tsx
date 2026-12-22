import type { Metadata, Viewport } from "next";
import { THEME_SCRIPT } from "@/components/ThemeToggle";
import { AuthProvider } from "@/lib/auth";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "NormaMonitor — ҳуқуқий таҳлил, бизнес учун", template: "%s · NormaMonitor" },
  description:
    "Қабул қилинган норматив-ҳуқуқий ҳужжатлар ва муҳокамадаги лойиҳалар бўйича бизнес тилидаги хулосалар: нима ўзгарди, кимга тегишли, қачондан ва нима қилиш керак.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ecefeb" },
    { media: "(prefers-color-scheme: dark)", color: "#0a1511" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="uz-Cyrl" suppressHydrationWarning>
      <head>
        {/* Applies the saved light/dark choice before the first paint. */}
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
