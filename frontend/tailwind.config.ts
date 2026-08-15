import type { Config } from "tailwindcss";

export default {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: {
          base: "#07070c",
          panel: "rgba(16, 18, 27, 0.72)",
          panelHi: "rgba(24, 26, 40, 0.9)",
          hover: "rgba(28, 30, 45, 0.95)",
        },
        line: "rgba(255, 255, 255, 0.06)",
        lineHi: "rgba(255, 255, 255, 0.12)",
        text: {
          primary: "#eaeaf2",
          secondary: "#8f8fa6",
          muted: "#5a5a70",
        },
        buy: "#00ffa3",
        watch: "#ffb800",
        skip: "#4a4a5a",
        cyan: {
          400: "#00d4ff",
          500: "#00b8e6",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      backdropBlur: { xs: "4px" },
      boxShadow: {
        glow: "0 0 20px rgba(0, 255, 163, 0.15)",
        panel: "0 1px 0 rgba(255,255,255,0.04) inset, 0 8px 24px -8px rgba(0,0,0,0.6)",
      },
    },
  },
  plugins: [],
} satisfies Config;
