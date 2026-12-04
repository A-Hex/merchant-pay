import { CheckCircle2Icon, DownloadIcon, FileSpreadsheetIcon, InfoIcon, LoaderCircleIcon, UploadIcon, XIcon } from "lucide-react";
import { useRef, useState, type DragEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { ApiError } from "@/api/client";
import type { ImportPreview } from "@/api/types";
import { StatusBadge } from "@/components/StatusBadge";
import { Badge, Button, Card, EmptyState, ErrorState, Spinner } from "@/components/ui";
import { useMe } from "@/features/auth/api";
import { formatDateTime, formatMoney, formatNumber } from "@/lib/format";
import { cn } from "@/lib/utils";
import { useImportHistory, usePreviewImport, useRunImport } from "./api";
import { translateRowError } from "./rowErrors";

const MAX_BYTES = 5 * 1024 * 1024;
const ACCEPT = [".csv", ".xlsx"];
const TEMPLATE =
  "transaction_id,occurred_at,amount,channel,status,category\n" +
  "EXEMPLE-0001,2026-11-19 10:30:00,1500.00,pos,accepted,Épicerie\n" +
  "EXEMPLE-0002,2026-11-19 11:05:00,820.50,ecommerce,declined,Épicerie\n";

/** Merchant-facing file import: choose → server preview → (map columns) → import → history. */
export function ImportsPage() {
  const { t } = useTranslation();
  const me = useMe();
  const isOwner = me.data?.role === "owner";
  const [file, setFile] = useState<File | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [localError, setLocalError] = useState<string | null>(null);
  const preview = usePreviewImport();
  const run = useRunImport();

  const choose = (f: File | null | undefined) => {
    run.reset();
    preview.reset();
    setMapping({});
    setLocalError(null);
    if (!f) return setFile(null);
    if (!ACCEPT.some((ext) => f.name.toLowerCase().endsWith(ext))) return setLocalError(t("imports.upload.unsupported_type"));
    if (f.size > MAX_BYTES) return setLocalError(t("imports.upload.too_large"));
    if (f.size === 0) return setLocalError(t("imports.upload.empty"));
    setFile(f);
    preview.mutate({ file: f });
  };

  const applyMapping = (next: Record<string, string>) => {
    setMapping(next);
    if (file) preview.mutate({ file, mapping: next });
  };

  const clear = () => { setFile(null); setMapping({}); preview.reset(); run.reset(); setLocalError(null); };

  return (
    <div className="space-y-4">
      <Card title={t("imports.title")}>
        <p className="max-w-3xl text-muted-foreground">{t("imports.intro")}</p>
        <div className="mt-3 flex items-start gap-2 rounded-lg bg-sky-500/10 p-3 text-xs text-sky-900 dark:text-sky-200">
          <InfoIcon className="mt-0.5 size-4 shrink-0" />
          <p>{t("imports.notLive")}</p>
        </div>
        {!isOwner && me.data && (
          <p className="mt-3 rounded-lg bg-amber-500/10 p-3 text-xs text-amber-900 dark:text-amber-200">{t("imports.ownerOnly")}</p>
        )}
      </Card>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {run.isSuccess ? (
            <ImportDone result={run.data} onAgain={clear} />
          ) : (
            <Card title={t("imports.step.choose")}>
              <DropZone file={file} onFile={choose} onClear={clear} />
              {localError && <p role="alert" className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{localError}</p>}
              {preview.isPending && <div className="mt-4"><Spinner rows={4} /></div>}
              {preview.isError && <UploadError error={preview.error} />}
            </Card>
          )}

          {!run.isSuccess && preview.data && file && (
            <PreviewPanel key={`${preview.data.source_name}:${JSON.stringify(preview.data.mapping)}`} p={preview.data} mapping={mapping} onMapping={applyMapping} isOwner={isOwner}
              importing={run.isPending} importError={run.error}
              onImport={() => run.mutate({ file, mapping })} />
          )}
        </div>

        <Card title={t("imports.format.title")}>
          <ul className="space-y-2 text-xs text-muted-foreground">
            <li>{t("imports.format.files")}</li>
            <li>{t("imports.format.required")}</li>
            <li>{t("imports.format.optional")}</li>
            <li>{t("imports.format.dates")}</li>
            <li>{t("imports.format.amounts")}</li>
            <li>{t("imports.format.values")}</li>
            <li>{t("imports.format.rules")}</li>
          </ul>
          <Button variant="outline" className="mt-4 w-full"
            onClick={() => download("modele-import-transactions.csv", TEMPLATE)}>
            <DownloadIcon />{t("imports.format.template")}
          </Button>
        </Card>
      </div>

      <History />
    </div>
  );
}

function download(name: string, text: string) {
  const url = URL.createObjectURL(new Blob(["﻿" + text], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

function DropZone({ file, onFile, onClear }: { file: File | null; onFile: (f: File | null | undefined) => void; onClear: () => void }) {
  const { t } = useTranslation();
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const drop = (e: DragEvent) => {
    e.preventDefault();
    setOver(false);
    onFile(e.dataTransfer.files?.[0]);
  };
  if (file) {
    return (
      <div className="flex items-center gap-3 rounded-lg border p-3">
        <FileSpreadsheetIcon className="size-5 text-muted-foreground" />
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium">{file.name}</p>
          <p className="text-xs text-muted-foreground">{formatNumber(Math.ceil(file.size / 1024))} Ko</p>
        </div>
        <Button variant="ghost" aria-label={t("imports.clear")} onClick={onClear}><XIcon /></Button>
      </div>
    );
  }
  return (
    <div onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={drop}
      className={cn("flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed px-4 py-10 text-center transition-colors",
        over ? "border-primary bg-primary/5" : "border-input")}>
      <div className="flex size-10 items-center justify-center rounded-full bg-muted text-muted-foreground"><UploadIcon className="size-5" /></div>
      <p className="text-sm">{t("imports.drop")}</p>
      <p className="text-xs text-muted-foreground">{t("imports.limits")}</p>
      <input ref={input} type="file" accept={ACCEPT.join(",")} className="sr-only" id="import-file"
        onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = ""; }} />
      <Button variant="outline" onClick={() => input.current?.click()}>{t("imports.browse")}</Button>
    </div>
  );
}

function UploadError({ error }: { error: unknown }) {
  const { t, i18n } = useTranslation();
  if (!(error instanceof ApiError)) return <div className="mt-3"><ErrorState /></div>;
  const key = error.status === 413 ? "imports.upload.too_large" : `imports.upload.${error.code}`;
  const text = i18n.exists(key) ? t(key) : error.status === 403 ? t("imports.ownerOnly") : t("imports.upload.generic");
  return <p role="alert" className="mt-3 rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">{text}</p>;
}

function Stat({ label, value, tone }: { label: string; value: number; tone?: "success" | "danger" | "muted" }) {
  return (
    <div className="rounded-lg border p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className={cn("mt-1 text-xl font-semibold tabular-nums", tone === "success" && "text-emerald-700 dark:text-emerald-400",
        tone === "danger" && value > 0 && "text-destructive", tone === "muted" && "text-muted-foreground")}>{formatNumber(value)}</p>
    </div>
  );
}

function PreviewPanel({ p, mapping, onMapping, isOwner, importing, importError, onImport }: {
  p: ImportPreview; mapping: Record<string, string>; onMapping: (m: Record<string, string>) => void; isOwner: boolean;
  importing: boolean; importError: unknown; onImport: () => void;
}) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<Record<string, string>>({ ...p.mapping, ...mapping });
  const fields = [...p.required_fields, ...p.optional_fields];
  const needsMapping = p.missing_fields.length > 0;
  return (
    <>
      <Card title={t("imports.step.check")}>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label={t("imports.stats.rows")} value={p.total_rows} />
          <Stat label={t("imports.stats.new")} value={p.new_rows} tone="success" />
          <Stat label={t("imports.stats.skipped")} value={p.skipped_rows} tone="muted" />
          <Stat label={t("imports.stats.errors")} value={p.error_count} tone="danger" />
        </div>
        <p className="mt-3 text-xs text-muted-foreground">
          {p.file.sheet ? t("imports.fileInfo.sheet", { sheet: p.file.sheet })
            : t("imports.fileInfo.csv", { delimiter: p.file.delimiter === "\t" ? "TAB" : p.file.delimiter, encoding: p.file.encoding })}
        </p>
        {p.previously_imported_at && (
          <p className="mt-3 rounded-lg bg-amber-500/10 p-3 text-xs text-amber-900 dark:text-amber-200">
            {t("imports.alreadyImported", { date: formatDateTime(p.previously_imported_at) })}
          </p>
        )}
        {needsMapping && (
          <p role="alert" className="mt-3 rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
            {t("imports.missing", { fields: p.missing_fields.map((f) => t(`imports.field.${f}`)).join(", ") })}
          </p>
        )}
      </Card>

      <Card title={t("imports.mapping.title")}>
        <p className="mb-3 text-xs text-muted-foreground">{t("imports.mapping.help")}</p>
        <div className="grid gap-3 sm:grid-cols-2">
          {fields.map((f) => (
            <label key={f} className="text-sm">
              <span className="mb-1 block font-medium">
                {t(`imports.field.${f}`)}{p.required_fields.includes(f) ? " *" : ""}
              </span>
              <select value={draft[f] ?? ""} onChange={(e) => setDraft({ ...draft, [f]: e.target.value })}
                className={cn("w-full rounded-lg border bg-background px-3 py-2 text-sm",
                  p.missing_fields.includes(f) ? "border-destructive" : "border-input")}>
                <option value="">{p.required_fields.includes(f) ? t("imports.mapping.choose") : t("imports.mapping.none")}</option>
                {p.headers.map((h) => <option key={h} value={h}>{h}</option>)}
              </select>
            </label>
          ))}
        </div>
        <Button variant="outline" className="mt-4" onClick={() => onMapping(draft)}>{t("imports.mapping.apply")}</Button>
      </Card>

      {p.errors.length > 0 && (
        <Card title={t("imports.errors.title", { count: p.error_count })}>
          <p className="mb-3 text-xs text-muted-foreground">{t("imports.errors.help")}</p>
          <div className="max-h-80 overflow-auto">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-card text-xs uppercase text-muted-foreground">
                <tr>{["row", "field", "problem"].map((h) => <th key={h} className="px-2 py-2 text-start font-medium">{t(`imports.errors.${h}`)}</th>)}</tr>
              </thead>
              <tbody className="divide-y divide-border">
                {p.errors.map((e, i) => (
                  <tr key={i}>
                    <td className="px-2 py-1.5 tabular-nums">{e.row_number}</td>
                    <td className="px-2 py-1.5">{t(`imports.field.${e.field}`, { defaultValue: e.field })}</td>
                    <td className="px-2 py-1.5">{translateRowError(e.message, t)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {p.error_count > p.errors.length && (
            <p className="mt-2 text-xs text-muted-foreground">{t("imports.errors.more", { shown: p.errors.length, total: p.error_count })}</p>
          )}
        </Card>
      )}

      {p.sample.length > 0 && (
        <Card title={t("imports.sample.title")}>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-xs uppercase text-muted-foreground">
                <tr>{["id", "date", "amount", "channel", "status"].map((h) => <th key={h} className="px-2 py-2 text-start font-medium">{t(`tx.${h}`)}</th>)}</tr>
              </thead>
              <tbody className="divide-y divide-border">
                {p.sample.map((r) => (
                  <tr key={r.transaction_id}>
                    <td className="px-2 py-1.5 font-mono text-xs">{r.transaction_id}</td>
                    <td className="px-2 py-1.5 whitespace-nowrap">{formatDateTime(r.occurred_at)}</td>
                    <td className="px-2 py-1.5 tabular-nums">{formatMoney(r.amount)}</td>
                    <td className="px-2 py-1.5">{t(`channel.${r.channel}`)}</td>
                    <td className="px-2 py-1.5"><StatusBadge status={r.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-2 text-xs text-muted-foreground">{t("imports.sample.note", { shown: p.sample.length, total: p.new_rows })}</p>
        </Card>
      )}

      <Card title={t("imports.step.confirm")}>
        {p.can_import ? (
          <p className="text-sm">{t("imports.confirm.ready", { count: p.new_rows, skipped: p.skipped_rows })}</p>
        ) : (
          <p className="text-sm text-muted-foreground">
            {needsMapping ? t("imports.confirm.mapFirst") : p.error_count > 0 ? t("imports.confirm.fixFirst")
              : t("imports.confirm.nothingNew")}
          </p>
        )}
        {importError ? <UploadError error={importError} /> : null}
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <Button disabled={!p.can_import || !isOwner || importing} onClick={onImport}>
            {importing ? <LoaderCircleIcon className="animate-spin" /> : <UploadIcon />}
            {t("imports.confirm.button", { count: p.new_rows })}
          </Button>
          {!isOwner && <span className="text-xs text-muted-foreground">{t("imports.ownerOnly")}</span>}
        </div>
        <p className="mt-3 text-xs text-muted-foreground">{t("imports.confirm.atomic")}</p>
      </Card>
    </>
  );
}

function ImportDone({ result, onAgain }: { result: { batch_id: string | null; imported_rows: number; skipped_rows: number }; onAgain: () => void }) {
  const { t } = useTranslation();
  return (
    <Card>
      <div className="flex flex-col items-start gap-3">
        <div className="flex items-center gap-2 text-emerald-700 dark:text-emerald-400">
          <CheckCircle2Icon className="size-5" />
          <p className="text-base font-semibold">
            {result.imported_rows > 0 ? t("imports.done.title", { count: result.imported_rows }) : t("imports.done.nothing")}
          </p>
        </div>
        {result.skipped_rows > 0 && <p className="text-sm text-muted-foreground">{t("imports.done.skipped", { count: result.skipped_rows })}</p>}
        {result.batch_id && <p className="text-xs text-muted-foreground">{t("imports.done.batch")} <span className="font-mono">{result.batch_id}</span></p>}
        <p className="text-xs text-muted-foreground">{t("imports.done.next")}</p>
        <div className="flex flex-wrap gap-2">
          <Link to="/transactions" className="inline-flex h-8 items-center rounded-lg border px-3 text-sm hover:bg-muted">{t("imports.done.viewTx")}</Link>
          <Link to="/alerts" className="inline-flex h-8 items-center rounded-lg border px-3 text-sm hover:bg-muted">{t("imports.done.alerts")}</Link>
          <Button variant="ghost" onClick={onAgain}>{t("imports.done.again")}</Button>
        </div>
      </div>
    </Card>
  );
}

function History() {
  const { t } = useTranslation();
  const q = useImportHistory();
  return (
    <Card title={t("imports.history.title")}>
      <p className="mb-3 text-xs text-muted-foreground">{t("imports.history.help")}</p>
      {q.isPending ? <Spinner /> : q.isError ? <ErrorState onRetry={() => q.refetch()} /> : q.data.length === 0 ? (
        <EmptyState>{t("imports.history.empty")}</EmptyState>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-muted-foreground">
              <tr>{["date", "source", "origin", "rows", "skipped"].map((h) => <th key={h} className="px-2 py-2 text-start font-medium">{t(`imports.history.${h}`)}</th>)}</tr>
            </thead>
            <tbody className="divide-y divide-border">
              {q.data.map((b) => (
                <tr key={b.batch_id}>
                  <td className="px-2 py-2 whitespace-nowrap">{formatDateTime(b.imported_at)}</td>
                  <td className="px-2 py-2">
                    <span className="break-all">{b.source_name}</span>
                    {b.uploaded_by_me && <span className="ms-2 text-xs text-muted-foreground">{t("imports.history.byYou")}</span>}
                  </td>
                  <td className="px-2 py-2">
                    <Badge tone={b.data_origin === "synthetic_demo" ? "warning" : b.data_origin === "merchant_upload" ? "info" : "neutral"}>
                      {t(`origin.${b.data_origin}`)}
                    </Badge>
                  </td>
                  <td className="px-2 py-2 tabular-nums">{formatNumber(b.rows_for_merchant)}</td>
                  <td className="px-2 py-2 tabular-nums text-muted-foreground">{formatNumber(b.skipped_rows)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
