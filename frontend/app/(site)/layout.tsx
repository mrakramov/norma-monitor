import SiteFooter from "@/components/SiteFooter";
import SiteHeader, { Strip } from "@/components/SiteHeader";

export default function SiteLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <SiteHeader />
      <Strip />
      <main>{children}</main>
      <SiteFooter />
    </>
  );
}
