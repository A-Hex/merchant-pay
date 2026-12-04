import type { TFunction } from "i18next";

/** Row messages come from the API in English; known shapes are shown translated, others as sent. */
const PATTERNS: [RegExp, string][] = [
  [/^missing value$/, "missing"],
  [/^Not a number: '(.*)'$/, "notNumber"],
  [/^Amount out of range: (.*)$/, "range"],
  [/^Unknown status '(.*)'$/, "status"],
  [/^Unknown channel '(.*)'$/, "channel"],
  [/^Unrecognised date '(.*)'$/, "date"],
  [/^Ambiguous amount '(.*?)'/, "ambiguous"],
  [/^Amount '(.*)' has more than 2 decimal places$/, "decimals"],
  [/^Belongs to merchant '(.*?)'/, "otherMerchant"],
  [/^Use 1-64 characters/, "idFormat"],
  [/^Duplicate of row (\d+) in this file$/, "duplicateRow"],
  [/already used; IDs must be unique$/, "idTaken"],
  [/history is never overwritten$/, "conflict"],
  [/^Longer than 100 characters$/, "tooLong"],
  [/^customer_token/, "token"],
];

export function translateRowError(message: string, t: TFunction): string {
  for (const [re, key] of PATTERNS) {
    const m = re.exec(message);
    if (m) return t(`imports.rowError.${key}`, { value: m[1] ?? "" });
  }
  return message;
}
