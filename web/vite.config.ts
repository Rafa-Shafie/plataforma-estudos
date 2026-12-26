/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { defineConfig, type Plugin } from "vite";
import { VitePWA } from "vite-plugin-pwa";

const COR_DO_TEMA = "#2f5bd3";

// O iPhone busca o ícone da tela de início sem o login, e atrás do Cloudflare Access (ADR 0026)
// recebia a tela de login no lugar da imagem. Dentro da página, o ícone chega junto com ela.
function iconeNaPagina(): Plugin {
  return {
    name: "icone-na-pagina",
    transformIndexHtml(html) {
      const png = readFileSync(new URL("./public/apple-touch-icon.png", import.meta.url));
      return html.replace(
        'href="/apple-touch-icon.png"',
        `href="data:image/png;base64,${png.toString("base64")}"`,
      );
    },
  };
}

export default defineConfig({
  plugins: [
    react(),
    iconeNaPagina(),
    VitePWA({
      registerType: "autoUpdate",
      // Pede o manifest com o login; sem isso, o navegador também recebe a tela de login.
      useCredentials: true,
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
