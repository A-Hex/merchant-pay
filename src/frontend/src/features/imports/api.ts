import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";
import type { ImportBatch, ImportPreview, ImportResult } from "@/api/types";

export type UploadArgs = { file: File; mapping?: Record<string, string> };

function query({ file, mapping }: UploadArgs) {
  return { filename: file.name, mapping: mapping && Object.keys(mapping).length ? JSON.stringify(mapping) : undefined };
}

/** Server-side read + validation. Writes nothing. */
export function usePreviewImport() {
  return useMutation({
    mutationFn: (args: UploadArgs) =>
      api<ImportPreview>("/imports/preview", { method: "POST", body: args.file, query: query(args) }),
  });
}

/** All-or-nothing import. The server re-validates the file; the preview is never trusted. */
export function useRunImport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (args: UploadArgs) => api<ImportResult>("/imports", { method: "POST", body: args.file, query: query(args) }),
    // every figure in the app derives from the ledger: refresh everything
    onSuccess: () => qc.invalidateQueries(),
  });
}

export function useImportHistory() {
  return useQuery({ queryKey: ["imports"], queryFn: () => api<ImportBatch[]>("/imports") });
}
