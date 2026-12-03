// @vitest-environment node
// Os tipos do front são gerados do OpenAPI da API (ADR 0024). Se alguém mudar a API e esquecer
// de rodar `npm run gerar:tipos`, este teste falha.
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { expect, it } from "vitest";

const WEB = fileURLToPath(new URL("../../", import.meta.url));
const ESQUEMA_OPENAPI = join(WEB, "..", "docs", "api", "openapi.json");
const TIPOS_VERSIONADOS = join(WEB, "src", "api", "esquema.d.ts");
const CLI = join(WEB, "node_modules", "openapi-typescript", "bin", "cli.js");

const semCr = (texto: string) => texto.replaceAll("\r\n", "\n");

it("os tipos versionados batem com docs/api/openapi.json", () => {
  const pasta = mkdtempSync(join(tmpdir(), "tipos-"));
  try {
    const gerado = join(pasta, "esquema.d.ts");
    execFileSync(process.execPath, [CLI, ESQUEMA_OPENAPI, "-o", gerado], { stdio: "pipe" });

    expect(semCr(readFileSync(TIPOS_VERSIONADOS, "utf-8"))).toBe(
      semCr(readFileSync(gerado, "utf-8")),
    );
  } finally {
    rmSync(pasta, { recursive: true, force: true });
  }
}, 30_000);
