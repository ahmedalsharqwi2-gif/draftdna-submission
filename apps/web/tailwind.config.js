/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Design tokens per docs UI design spec (00-05), deep navy + cyan + restrained violet.
        bg: "#0B1220",
        panel: "#121B2E",
        edge: "#1F2C46",
        cyan: { DEFAULT: "#22D3EE", dim: "#67E8F9" },
        violet: { DEFAULT: "#8B5CF6", dim: "#A78BFA" },
        ink: {
          DEFAULT: "#E6EDF7",
          mute: "#94A3B8",
          faint: "#64748B",
        },
        warn: "#F59E0B",
        danger: "#F87171",
        ok: "#34D399",
      },
      fontFamily: {
        sans: [
          "Inter", "ui-sans-serif", "system-ui", "-apple-system",
          "Segoe UI", "Roboto", "Helvetica Neue", "Arial", "sans-serif",
        ],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
    },
  },
  plugins: [],
};
