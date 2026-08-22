import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        cyber: {
          50: "#ecfeff",
          100: "#cffafe",
          400: "#22d3ee",
          500: "#06b6d4",
          700: "#0e7490",
          900: "#164e63",
          950: "#083344"
        },
        intelligence: {
          navy: "#0f172a",
          panel: "#111827",
          border: "#1f2937"
        }
      },
      boxShadow: {
        glow: "0 0 30px rgba(34, 211, 238, 0.18)"
      }
    }
  },
  plugins: []
};

export default config;
