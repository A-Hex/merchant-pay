import {
  ArrowDownIcon, ArrowRightIcon, BellRingIcon, ChartAreaIcon, CheckIcon, FileSpreadsheetIcon, FileTextIcon, FlaskConicalIcon,
  KeyRoundIcon, LayersIcon, ListChecksIcon, LoaderCircleIcon, LockIcon, ScaleIcon, ShieldCheckIcon, UploadIcon, WalletIcon,
} from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { useMutation } from "@tanstack/react-query";
import { api, ApiError } from "@/api/client";
import type { DemoRequest } from "@/api/types";
import { buttonVariants } from "@/components/ui/button";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { SITE } from "@/config/site";
import { cn } from "@/lib/utils";
import { SiteLayout } from "./SiteLayout";

const FEATURES: { key: string; icon: ReactNode }[] = [
  { key: "ledger", icon: <ListChecksIcon /> },
  { key: "collections", icon: <WalletIcon /> },
  { key: "alerts", icon: <BellRingIcon /> },
  { key: "insights", icon: <ChartAreaIcon /> },
  { key: "simulator", icon: <FlaskConicalIcon /> },
  { key: "reports", icon: <FileTextIcon /> },
  { key: "import", icon: <UploadIcon /> },
  { key: "tenancy", icon: <LayersIcon /> },
];
const STEPS = ["export", "import", "analyse", "decide"] as const;
const SAFEGUARDS: { key: string; icon: ReactNode }[] = [
  { key: "noFunds", icon: <ScaleIcon /> },
  { key: "noCards", icon: <ShieldCheckIcon /> },
  { key: "passwords", icon: <KeyRoundIcon /> },
  { key: "isolation", icon: <LayersIcon /> },
  { key: "sessions", icon: <LockIcon /> },
  { key: "audit", icon: <ListChecksIcon /> },
];
const FAQ = ["what", "payments", "satim", "data", "formats", "synthetic", "insights", "security", "languages"] as const;

export function HomePage() {
  const { t } = useTranslation();
  return (
    <SiteLayout>
      {/* Hero */}
      <section className="border-b bg-gradient-to-b from-muted/50 to-background">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-16 md:py-24 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
          <div>
            <p className="mb-4 inline-flex items-center gap-2 rounded-full border bg-background px-3 py-1 text-xs text-muted-foreground">
              <span className="size-1.5 rounded-full bg-emerald-500" />{t("site.hero.eyebrow")}
            </p>
            <h1 className="text-4xl font-semibold tracking-tight text-balance md:text-5xl">{t("site.hero.title")}</h1>
            <p className="mt-5 max-w-xl text-lg text-muted-foreground text-pretty">{t("site.hero.subtitle")}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <a href="#contact" className={buttonVariants({ size: "lg" })}>{t("site.cta.demo")}<ArrowRightIcon className="rtl:rotate-180" /></a>
              <Link to="/login" className={buttonVariants({ size: "lg", variant: "outline" })}>{t("site.cta.signIn")}</Link>
            </div>
            <p className="mt-6 max-w-xl text-xs text-muted-foreground">{t("site.hero.note")}</p>
          </div>
          <FlowDiagram />
        </div>
      </section>

      {/* Product */}
      <Section id="product" eyebrow={t("site.product.eyebrow")} title={t("site.product.title")} lead={t("site.product.lead")}>
        <div className="grid gap-4 md:grid-cols-3">
          {(["see", "understand", "decide"] as const).map((k, i) => (
            <div key={k} className="rounded-xl border bg-card p-6">
              <p className="text-xs font-medium text-muted-foreground tabular-nums">0{i + 1}</p>
              <h3 className="mt-2 font-semibold">{t(`site.product.${k}.title`)}</h3>
              <p className="mt-2 text-sm text-muted-foreground">{t(`site.product.${k}.body`)}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* Features */}
      <Section id="features" eyebrow={t("site.features.eyebrow")} title={t("site.features.title")} lead={t("site.features.lead")} muted>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((f) => (
            <div key={f.key} className="rounded-xl border bg-card p-5">
              <div className="flex size-9 items-center justify-center rounded-lg bg-primary/10 text-primary [&_svg]:size-4">{f.icon}</div>
              <h3 className="mt-4 text-sm font-semibold">{t(`site.features.${f.key}.title`)}</h3>
              <p className="mt-1.5 text-sm text-muted-foreground">{t(`site.features.${f.key}.body`)}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* How it works */}
      <Section id="how" eyebrow={t("site.how.eyebrow")} title={t("site.how.title")} lead={t("site.how.lead")}>
        <ol className="grid gap-4 md:grid-cols-4">
          {STEPS.map((s, i) => (
            <li key={s} className="relative rounded-xl border bg-card p-5">
              <span className="flex size-7 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground tabular-nums">{i + 1}</span>
              <h3 className="mt-3 text-sm font-semibold">{t(`site.how.${s}.title`)}</h3>
              <p className="mt-1.5 text-sm text-muted-foreground">{t(`site.how.${s}.body`)}</p>
            </li>
          ))}
        </ol>
        <p className="mt-6 rounded-lg border-s-4 border-amber-500 bg-amber-500/5 px-4 py-3 text-sm text-muted-foreground">{t("site.how.note")}</p>
      </Section>

      {/* Security */}
      <Section id="security" eyebrow={t("site.security.eyebrow")} title={t("site.security.title")} lead={t("site.security.lead")} muted>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {SAFEGUARDS.map((g) => (
            <div key={g.key} className="flex gap-3 rounded-xl border bg-card p-5">
              <div className="mt-0.5 text-primary [&_svg]:size-5">{g.icon}</div>
              <div>
                <h3 className="text-sm font-semibold">{t(`site.security.${g.key}.title`)}</h3>
                <p className="mt-1 text-sm text-muted-foreground">{t(`site.security.${g.key}.body`)}</p>
              </div>
            </div>
          ))}
        </div>
        <p className="mt-6 text-xs text-muted-foreground">{t("site.security.honesty")}</p>
      </Section>

      {/* FAQ */}
      <Section id="faq" eyebrow={t("site.faq.eyebrow")} title={t("site.faq.title")}>
        <div className="divide-y rounded-xl border bg-card">
          {FAQ.map((q) => (
            <details key={q} className="group px-5 py-4">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-medium">
                {t(`site.faq.${q}.q`)}
                <ArrowDownIcon className="size-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
              </summary>
              <p className="mt-3 text-sm text-muted-foreground">{t(`site.faq.${q}.a`)}</p>
            </details>
          ))}
        </div>
      </Section>

      {/* Contact */}
      <Section id="contact" eyebrow={t("site.contact.eyebrow")} title={t("site.contact.title")} lead={t("site.contact.lead")} muted>
        <div className="grid gap-8 lg:grid-cols-[1fr_1.4fr]">
          <div className="space-y-4 text-sm text-muted-foreground">
            <p>{t("site.contact.what")}</p>
            <ul className="space-y-2">
              {(["demo", "pilot", "questions"] as const).map((k) => (
                <li key={k} className="flex gap-2"><CheckIcon className="mt-0.5 size-4 shrink-0 text-emerald-600" />{t(`site.contact.reasons.${k}`)}</li>
              ))}
            </ul>
            {(SITE.contactEmail || SITE.contactPhone) && (
              <div className="rounded-xl border bg-card p-4 text-foreground">
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{t("site.contact.direct")}</p>
                {SITE.contactEmail && <p className="mt-2"><a className="underline" dir="ltr" href={`mailto:${SITE.contactEmail}`}>{SITE.contactEmail}</a></p>}
                {SITE.contactPhone && <p className="mt-1" dir="ltr">{SITE.contactPhone}</p>}
              </div>
            )}
          </div>
          <DemoRequestForm />
        </div>
      </Section>
    </SiteLayout>
  );
}

function Section({ id, eyebrow, title, lead, muted, children }: {
  id: string; eyebrow: string; title: string; lead?: string; muted?: boolean; children: ReactNode;
}) {
  return (
    <section id={id} className={cn("scroll-mt-20 border-b", muted && "bg-muted/30")}>
      <div className="mx-auto max-w-6xl px-4 py-16 md:py-20">
        <p className="text-xs font-semibold uppercase tracking-wider text-primary">{eyebrow}</p>
        <h2 className="mt-2 max-w-2xl text-2xl font-semibold tracking-tight text-balance md:text-3xl">{title}</h2>
        {lead && <p className="mt-3 max-w-2xl text-muted-foreground">{lead}</p>}
        <div className="mt-10">{children}</div>
      </div>
    </section>
  );
}

/** Honest schematic of the workflow (no figures, no fake screenshot). */
function FlowDiagram() {
  const { t } = useTranslation();
  const steps = [
    { icon: <FileSpreadsheetIcon />, title: t("site.flow.source"), body: t("site.flow.sourceBody") },
    { icon: <ShieldCheckIcon />, title: t("site.flow.validate"), body: t("site.flow.validateBody") },
    { icon: <ChartAreaIcon />, title: t("site.flow.analyse"), body: t("site.flow.analyseBody") },
    { icon: <BellRingIcon />, title: t("site.flow.act"), body: t("site.flow.actBody") },
  ];
  return (
    <figure className="rounded-2xl border bg-card p-5 shadow-sm" aria-label={t("site.flow.label")}>
      <ol className="space-y-3">
        {steps.map((s, i) => (
          <li key={i} className="flex items-start gap-3 rounded-xl border bg-background p-4">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary [&_svg]:size-4">{s.icon}</div>
            <div>
              <p className="text-sm font-semibold">{s.title}</p>
              <p className="mt-0.5 text-xs text-muted-foreground">{s.body}</p>
            </div>
          </li>
        ))}
      </ol>
      <figcaption className="mt-4 text-center text-xs text-muted-foreground">{t("site.flow.caption")}</figcaption>
    </figure>
  );
}

const EMPTY = { name: "", organization: "", email: "", phone: "", message: "", consent: false, website: "" };

function DemoRequestForm() {
  const { t, i18n } = useTranslation();
  const [form, setForm] = useState(EMPTY);
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const send = useMutation({
    mutationFn: (body: DemoRequest) => api<{ status: string }>("/public/demo-requests", { method: "POST", body: JSON.stringify(body) }),
  });
  const errors = {
    name: form.name.trim().length < 2 ? t("site.contact.form.errors.name") : null,
    organization: form.organization.trim().length < 2 ? t("site.contact.form.errors.organization") : null,
    email: !/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(form.email.trim()) ? t("site.contact.form.errors.email") : null,
    phone: form.phone.trim() && !/^[0-9+()./\s-]{6,40}$/.test(form.phone.trim()) ? t("site.contact.form.errors.phone") : null,
    consent: !form.consent ? t("site.contact.form.errors.consent") : null,
  };
  const invalid = Object.values(errors).some(Boolean);
  const set = (k: keyof typeof EMPTY) => (v: string | boolean) => setForm((f) => ({ ...f, [k]: v }));
  const blur = (k: string) => () => setTouched((x) => ({ ...x, [k]: true }));
  const show = (k: keyof typeof errors) => (touched[k] ? errors[k] : null);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    setTouched({ name: true, organization: true, email: true, phone: true, consent: true });
    if (invalid) return;
    send.mutate({
      name: form.name.trim(), organization: form.organization.trim(), email: form.email.trim(),
      phone: form.phone.trim() || null, message: form.message.trim(), locale: i18n.language === "ar" ? "ar" : "fr",
      consent: form.consent, website: form.website,
    });
  };

  if (send.isSuccess) {
    return (
      <div role="status" className="rounded-2xl border bg-card p-8">
        <div className="flex size-10 items-center justify-center rounded-full bg-emerald-500/10 text-emerald-600"><CheckIcon /></div>
        <h3 className="mt-4 text-lg font-semibold">{t("site.contact.form.sentTitle")}</h3>
        <p className="mt-2 text-sm text-muted-foreground">{t("site.contact.form.sentBody")}</p>
        <Button variant="outline" className="mt-6" onClick={() => { setForm(EMPTY); setTouched({}); send.reset(); }}>
          {t("site.contact.form.another")}
        </Button>
      </div>
    );
  }

  const apiError = send.error instanceof ApiError ? send.error : null;
  return (
    <form onSubmit={submit} noValidate className="space-y-4 rounded-2xl border bg-card p-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field id="dr-name" label={t("site.contact.form.name")} error={show("name")}>
          <Input id="dr-name" autoComplete="name" required value={form.name} maxLength={120} aria-invalid={!!show("name")}
            onChange={(e) => set("name")(e.target.value)} onBlur={blur("name")} />
        </Field>
        <Field id="dr-org" label={t("site.contact.form.organization")} error={show("organization")}>
          <Input id="dr-org" autoComplete="organization" required value={form.organization} maxLength={160}
            aria-invalid={!!show("organization")} onChange={(e) => set("organization")(e.target.value)} onBlur={blur("organization")} />
        </Field>
        <Field id="dr-email" label={t("site.contact.form.email")} error={show("email")}>
          <Input id="dr-email" type="email" dir="ltr" autoComplete="email" required value={form.email} maxLength={254}
            aria-invalid={!!show("email")} onChange={(e) => set("email")(e.target.value)} onBlur={blur("email")} />
        </Field>
        <Field id="dr-phone" label={t("site.contact.form.phone")} hint={t("site.contact.form.optional")} error={show("phone")}>
          <Input id="dr-phone" type="tel" dir="ltr" autoComplete="tel" value={form.phone} maxLength={40}
            aria-invalid={!!show("phone")} onChange={(e) => set("phone")(e.target.value)} onBlur={blur("phone")} />
        </Field>
      </div>
      <Field id="dr-message" label={t("site.contact.form.message")} hint={t("site.contact.form.optional")}>
        <Textarea id="dr-message" rows={4} maxLength={2000} value={form.message} placeholder={t("site.contact.form.messageHint")}
          onChange={(e) => set("message")(e.target.value)} />
      </Field>
      {/* honeypot: hidden from people and assistive tech */}
      <div aria-hidden className="absolute -start-[9999px] h-0 w-0 overflow-hidden">
        <label htmlFor="dr-website">Website</label>
        <input id="dr-website" tabIndex={-1} autoComplete="off" value={form.website} onChange={(e) => set("website")(e.target.value)} />
      </div>
      <div>
        <label className="flex items-start gap-2 text-sm">
          <input type="checkbox" className="mt-1 size-4 accent-[var(--primary)]" checked={form.consent}
            onChange={(e) => { set("consent")(e.target.checked); blur("consent")(); }} />
          <span>{t("site.contact.form.consent")} <Link to="/legal/privacy" className="underline">{t("site.legal.privacy.title")}</Link></span>
        </label>
        {show("consent") && <p className="mt-1 text-xs text-destructive">{show("consent")}</p>}
      </div>
      {apiError && (
        <p role="alert" className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {apiError.status === 429 ? t("site.contact.form.errors.tooMany") : apiError.status === 422
            ? t("site.contact.form.errors.invalid") : t("site.contact.form.errors.server")}
        </p>
      )}
      {send.isError && !apiError && (
        <p role="alert" className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{t("site.contact.form.errors.network")}</p>
      )}
      <Button type="submit" size="lg" className="w-full sm:w-auto" disabled={send.isPending}>
        {send.isPending && <LoaderCircleIcon className="animate-spin" />}{t("site.contact.form.submit")}
      </Button>
    </form>
  );
}

function Field({ id, label, hint, error, children }: { id: string; label: string; hint?: string; error?: string | null; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}{hint && <span className="ms-1 font-normal text-muted-foreground">({hint})</span>}
      </label>
      {children}
      {error && <p className="mt-1 text-xs text-destructive">{error}</p>}
    </div>
  );
}
