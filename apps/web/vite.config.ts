import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ command }) => ({
  // GitHub Pages serves the app from /draftdna-submission/ (the submission repository; the old
  // /draftdna/ deployment is gone), so a build without this base path emits root-relative asset
  // URLs and the deployed page loads blank. Dev keeps "/".
  base: command === "build" ? (process.env.VITE_BASE ?? "/draftdna-submission/") : "/",
  plugins: [react()],
  resolve: {
    alias: {
      "@draftdna/contracts": fileURLToPath(
        new URL("../../packages/contracts/src/index.ts", import.meta.url),
      ),
    },
  },
  server: {
    port: 5173,
    fs: { allow: ["../.."] },
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api/, ""),
      },
    },
  },
  preview: {
    port: 4173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/api/, ""),
      },
    },
  },
}));
