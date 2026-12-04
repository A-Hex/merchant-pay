import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";

// HTTPS=1 (make dev-front-https) serves the app over TLS with the certificate from `make certs`.
const certDir = fileURLToPath(new URL("../../certs/", import.meta.url));
function httpsOptions() {
  if (process.env.HTTPS !== "1") return undefined;
  const cert = certDir + "localhost.pem", key = certDir + "localhost-key.pem";
  if (!existsSync(cert) || !existsSync(key)) throw new Error("HTTPS=1 but no certificate: run `make certs` first.");
  return { cert: readFileSync(cert), key: readFileSync(key) };
}
const https = httpsOptions();

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    port: Number(process.env.PORT ?? 5173),
    https,
    // Same-origin in dev: the httpOnly session cookie works without CORS tricks.
    // xfwd: forward the browser's host (X-Forwarded-Host) so the API's same-site Origin check works
    // whichever address the app is opened from (localhost, 127.0.0.1, LAN IP).
    // API_PROXY_TARGET lets a second backend (e.g. a QA instance on :8001) be used without edits.
    proxy: { "/api": { target: process.env.API_PROXY_TARGET ?? "http://localhost:8000", xfwd: true } },
  },
  preview: { https },
});
