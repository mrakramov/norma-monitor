import type { Metadata, Viewport } from "next";
import TgShell from "@/components/TgShell";

export const metadata: Metadata = { title: "Telegram илова" };
export const viewport: Viewport = { width: "device-width", initialScale: 1, maximumScale: 1, viewportFit: "cover" };

export default function TgLayout({ children }: { children: React.ReactNode }) {
  return <TgShell>{children}</TgShell>;
}
