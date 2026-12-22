import Link from "next/link";
import Brand from "./Brand";
import ThemeToggle from "./ThemeToggle";

/** Split screen of the prototype's login page: night-green story left, form right. */
export default function AuthFrame({ children }: { children: React.ReactNode }) {
  return (
    <div className="auth">
      <aside className="auth-aside">
        <Brand />
        <h1>Ҳуқуқий таҳлил учун иш майдони</h1>
        <p>НҲҲ лойиҳалари ва қабул қилинган ҳужжатларнинг бизнесга таъсири. Батафсил хулоса, амалий ҳаракат ва муддатлар.</p>
        <ul>
          <li>Лойиҳа ва қабул қилинган НҲҲ: алоҳида таҳлил</li>
          <li>Битта ҳужжатдан батафсил хулоса ва Telegram пост</li>
          <li>Соҳангиз бўйича лента ва манбали савол-жавоб</li>
        </ul>
        <Link className="back" href="/">← Сайтга қайтиш</Link>
      </aside>
      <main className="auth-main">{children}</main>
      <div className="auth-top">
        <ThemeToggle />
      </div>
    </div>
  );
}
