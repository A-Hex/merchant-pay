/**
 * Deployment-specific public information. Nothing here is invented: unset values are simply not
 * shown (or shown as "to be completed by the publisher" on the legal notice). Set them in
 * src/frontend/.env.local (dev) or as build-time variables (production). See .env.example.
 */
const env = import.meta.env;
const clean = (v: string | undefined) => (v && v.trim() ? v.trim() : undefined);

export const SITE = {
  contactEmail: clean(env.VITE_CONTACT_EMAIL),
  contactPhone: clean(env.VITE_CONTACT_PHONE),
  legalEntity: clean(env.VITE_LEGAL_ENTITY),
  legalAddress: clean(env.VITE_LEGAL_ADDRESS),
  legalRegistration: clean(env.VITE_LEGAL_REGISTRATION),
  /** Shows the synthetic demo account on the login page. Never enable in production. */
  demoMode: env.VITE_DEMO_MODE === "true",
};
