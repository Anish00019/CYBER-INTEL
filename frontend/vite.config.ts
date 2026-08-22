/// <reference types="vitest" />

import { resolve } from "node:path";

import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const rootEnv = loadEnv(mode, resolve(process.cwd(), ".."), "");
  const localEnv = loadEnv(mode, process.cwd(), "");
  const env = { ...rootEnv, ...localEnv, ...process.env };
  const backendPort = env.BACKEND_PORT ?? "8000";

  return {
    plugins: [react()],
    server: {
      host: "0.0.0.0",
      allowedHosts: true,
      port: Number(env.FRONTEND_PORT ?? 5173),
      strictPort: true,
      proxy: {
        "/api": {
          target: `http://localhost:${backendPort}`,
          changeOrigin: true,
          secure: false,
        },
      },
    },
    preview: {
      host: "0.0.0.0",
      port: Number(env.FRONTEND_PORT ?? 5173),
      strictPort: true,
    },
    test: {
      globals: true,
      environment: "jsdom",
      setupFiles: ["./src/tests/setup.ts"],
    },
  };
});
