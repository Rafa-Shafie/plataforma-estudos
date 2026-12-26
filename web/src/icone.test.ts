// @vitest-environment node
// O endereço público fica atrás de um login, e o iPhone busca o ícone da tela de início sem ele:
// recebia a tela de login e desenhava uma letra no lugar do pássaro. O teste compila de verdade,
// porque as duas correções só existem na página compilada.
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { build } from "vite";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

const SAIDA = mkdtempSync(join(tmpdir(), "pwa-"));
let pagina = "";

describe("ícone da tela de início", () => {
  beforeAll(async () => {
    await build({ logLevel: "silent", build: { outDir: SAIDA, emptyOutDir: true } });
    pagina = readFileSync(join(SAIDA, "index.html"), "utf-8");
  }, 60_000);

  afterAll(() => {
    rmSync(SAIDA, { recursive: true, force: true });
  });

  it("vai dentro da própria página", () => {
    const png = readFileSync("public/apple-touch-icon.png").toString("base64");
    expect(pagina).toContain(`<link rel="apple-touch-icon" href="data:image/png;base64,${png}"`);
  });

  it("o manifest é pedido com o login", () => {
    expect(pagina).toMatch(/<link rel="manifest"[^>]* crossorigin="use-credentials"/);
  });
});
