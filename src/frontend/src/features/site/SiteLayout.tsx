import { MenuIcon, XIcon } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router";
import { Logo } from "@/components/Logo";
import { ThemeToggle } from "@/components/theme";
import { Button, buttonVariants } from "@/components/ui/button";
import { SITE } from "@/config/site";
import { useMe } from "@/features/auth/api";

export const SECTIONS = ["product", "features", "how", "security", "faq", "contact"] as const;

/** Public website shell: sticky header (anchors, language, sign-in) + footer with legal links. */
export function SiteLayout({ children }: { children: ReactNode }) {
  const { t, i18n } = useTranslation();
  const { pathname, hash } = useLocation();
  const me = useMe();
  const signedIn = me.isSuccess;
  const [open, setOpen] = useState(false);

  useEffect(() => {
    document.title = `CEO-Pay · ${t("site.meta.title")}`;
  }, [t, i18n.language]);
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ behavior: "smooth" });
    else window.scrollTo(0, 0);
  }, [pathname, hash]);

  const anchor = (id: string) => (pathname === "/welcome" ? `#${id}` : `/welcome#${id}`);
  const otherLang = i18n.language === "ar" ? "fr" : "ar";

  return (
    <div className="min-h-svh bg-background text-foreground">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:start-2 focus:top-2 focus:z-50 focus:rounded focus:bg-background focus:px-3 focus:py-2">
        {t("site.skip")}
      </a>
      <header className="sticky top-0 z-40 border-b bg-background/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4">
          <Link to="/welcome" aria-label="CEO-Pay"><Logo /></Link>
          <nav aria-label={t("site.nav.label")} className="ms-6 hidden items-center gap-5 text-sm text-muted-foreground lg:flex">
            {SECTIONS.map((s) => <a key={s} href={anchor(s)} className="hover:text-foreground">{t(`site.nav.${s}`)}</a>)}
          </nav>
          <div className="ms-auto flex items-center gap-1">
            <Button variant="ghost" size="sm" onClick={() => i18n.changeLanguage(otherLang)} lang={otherLang}>
              {otherLang === "ar" ? "العربية" : "Français"}
            </Button>
            <ThemeToggle />
            <Link to={signedIn ? "/" : "/login"} className={buttonVariants({ size: "sm", className: "hidden sm:inline-flex" })}>
              {signedIn ? t("site.cta.openApp") : t("site.cta.signIn")}
            </Link>
            <Button variant="ghost" size="icon-sm" className="lg:hidden" aria-expanded={open} aria-controls="site-mobile-nav"
              aria-label={t("site.nav.menu")} onClick={() => setOpen((o) => !o)}>
              {open ? <XIcon /> : <MenuIcon />}
            </Button>
          </div>
        </div>
        {open && (
          <nav id="site-mobile-nav" aria-label={t("site.nav.label")} className="border-t px-4 py-3 lg:hidden">
            <ul className="grid gap-1 text-sm">
              {SECTIONS.map((s) => (
                <li key={s}><a href={anchor(s)} onClick={() => setOpen(false)} className="block rounded px-2 py-2 hover:bg-muted">{t(`site.nav.${s}`)}</a></li>
              ))}
              <li><Link to={signedIn ? "/" : "/login"} className="block rounded px-2 py-2 font-medium hover:bg-muted">
                {signedIn ? t("site.cta.openApp") : t("site.cta.signIn")}</Link></li>
            </ul>
          </nav>
        )}
      </header>

      <main id="main">{children}</main>

      <footer className="border-t bg-muted/30">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div className="space-y-3">
            <Logo />
            <p className="text-xs leading-relaxed text-muted-foreground">{t("site.footer.about")}</p>
          </div>
          <FooterCol title={t("site.footer.product")}>
            {SECTIONS.slice(0, 4).map((s) => <a key={s} href={anchor(s)}>{t(`site.nav.${s}`)}</a>)}
          </FooterCol>
          <FooterCol title={t("site.footer.company")}>
            <a href={anchor("faq")}>{t("site.nav.faq")}</a>
            <a href={anchor("contact")}>{t("site.nav.contact")}</a>
            <Link to="/login">{t("site.cta.signIn")}</Link>
            {SITE.contactEmail && <a href={`mailto:${SITE.contactEmail}`} dir="ltr">{SITE.contactEmail}</a>}
          </FooterCol>
          <FooterCol title={t("site.footer.legal")}>
            <Link to="/legal/notice">{t("site.legal.notice.title")}</Link>
            <Link to="/legal/privacy">{t("site.legal.privacy.title")}</Link>
            <Link to="/legal/terms">{t("site.legal.terms.title")}</Link>
          </FooterCol>
        </div>
        <div className="border-t">
          <p className="mx-auto max-w-6xl px-4 py-4 text-xs text-muted-foreground">
            © 2026 {SITE.legalEntity ?? "CEO-Pay"} · {t("site.footer.disclaimer")}
          </p>
        </div>
      </footer>
    </div>
  );
}

function FooterCol({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div>
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-muted-foreground">{title}</p>
      <div className="flex flex-col gap-2 [&_a]:text-foreground/80 [&_a:hover]:text-foreground">{children}</div>
    </div>
  );
}
