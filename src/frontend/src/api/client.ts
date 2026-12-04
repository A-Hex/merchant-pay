/** Thin fetch wrapper. Cookies (httpOnly session) are sent automatically; never store tokens in JS. */
export class ApiError extends Error {
  readonly status: number;
  /** Machine-readable error code from the API body ({detail, code}), when present. */
  readonly code: string | undefined;
  constructor(status: number, message: string, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

type QueryValue = string | number | boolean | null | undefined | Array<string | number>;
type Options = RequestInit & { query?: Record<string, QueryValue> };

const BASE = "/api/v1";

export async function api<T>(path: string, { query, headers, ...init }: Options = {}): Promise<T> {
  const url = new URL(BASE + path, window.location.origin);
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value === undefined || value === null || value === "") continue;
    if (Array.isArray(value)) value.forEach((v) => url.searchParams.append(key, String(v)));
    else url.searchParams.set(key, String(value));
  }
  // A Blob/File body is sent raw (file uploads); everything else is JSON.
  const isRaw = init.body instanceof Blob || init.body instanceof ArrayBuffer;
  const res = await fetch(url, {
    credentials: "include",
    ...init,
    headers: { "Content-Type": isRaw ? "application/octet-stream" : "application/json", ...headers },
  });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    let code: string | undefined;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
      code = typeof body.code === "string" ? body.code : undefined;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail), code);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}
