import { useTranslation } from "react-i18next";
import { Navigate, useParams } from "react-router";
import { SITE } from "@/config/site";
import { SiteLayout } from "./SiteLayout";

const DOCS = { notice: 3, privacy: 7, terms: 6 } as const;
type Doc = keyof typeof DOCS;

/** Legal notice, privacy policy and terms. Drafts: every page says it must be validated by counsel. */
export function LegalPage() {
  const { t } = useTranslation();
  const { doc } = useParams();
  if (!doc || !(doc in DOCS)) return <Navigate to="/welcome" replace />;
  const d = doc as Doc;
  const missing = t("site.legal.toComplete");
  return (
    <SiteLayout>
      <article className="mx-auto max-w-3xl px-4 py-14">
        <h1 className="text-3xl font-semibold tracking-tight">{t(`site.legal.${d}.title`)}</h1>
        <p className="mt-3 rounded-lg border-s-4 border-amber-500 bg-amber-500/5 px-4 py-3 text-sm text-muted-foreground">{t("site.legal.draft")}</p>
        {d === "notice" && (
          <dl className="mt-8 grid gap-4 rounded-xl border p-5 text-sm sm:grid-cols-[12rem_1fr]">
            <dt className="text-muted-foreground">{t("site.legal.notice.entity")}</dt><dd>{SITE.legalEntity ?? missing}</dd>
            <dt className="text-muted-foreground">{t("site.legal.notice.address")}</dt><dd>{SITE.legalAddress ?? missing}</dd>
            <dt className="text-muted-foreground">{t("site.legal.notice.registration")}</dt><dd>{SITE.legalRegistration ?? missing}</dd>
            <dt className="text-muted-foreground">{t("site.legal.notice.contact")}</dt>
            <dd dir="ltr" className="text-start">{SITE.contactEmail ?? missing}</dd>
          </dl>
        )}
        <div className="mt-8 space-y-6">
          {Array.from({ length: DOCS[d] }, (_, i) => (
            <section key={i}>
              <h2 className="text-lg font-semibold">{t(`site.legal.${d}.s${i + 1}.h`)}</h2>
              <p className="mt-2 leading-relaxed text-muted-foreground">{t(`site.legal.${d}.s${i + 1}.p`)}</p>
            </section>
          ))}
        </div>
      </article>
    </SiteLayout>
  );
}
