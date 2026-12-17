/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

const COR_DO_TEMA = "#2f5bd3";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["favicon.svg", "passaro.svg", "apple-touch-icon.png"],
      manifest: {
        name: "Plataforma de Estudos",
        short_name: "Estudos",
        description: "A revisão do dia.",
        lang: "pt-BR",
        start_url: "/",
        display: "standalone",
        background_color: "#f6f5f1",
        theme_color: COR_DO_TEMA,
        icons: [
          { src: "icone-192.png", sizes: "192x192", type: "image/png" },
          { src: "icone-512.png", sizes: "512x512", type: "image/png" },
          {
            src: "icone-maskable-512.png",
            sizes: "512x512",
            type: "image/png",
            purpose: "maskable",
          },
        ],
      },
      // O service worker guarda só o app. Os dados vêm sempre da API, nunca do cache.
      // O lembrete (ADR 0055) precisa que o service worker trate o aviso que chega.
      workbox: { navigateFallbackDenylist: [/^\/api\//], importScripts: ["lembrete-sw.js"] },
    }),
  ],
  // Em desenvolvimento, o Vite repassa /api para a API local (scripts/servir.py).
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/teste/preparar.ts"],
    env: { TZ: "America/Sao_Paulo" },
  },
});
