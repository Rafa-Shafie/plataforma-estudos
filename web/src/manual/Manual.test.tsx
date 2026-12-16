import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { GRUPOS_DE_FERRAMENTAS, TEXTO_DAS_INSTRUCOES } from "./conteudo";
import { Manual } from "./Manual";

// O Vitest roda na pasta web/; os documentos ficam um nível acima.
const doRepositorio = (caminho: string) => readFileSync(resolve("..", caminho), "utf-8");

describe("Manual", () => {
  it("explica todas as ferramentas que o servidor oferece, e só elas", () => {
    const esquema = JSON.parse(doRepositorio("docs/api/mcp.json")) as {
      ferramentas: { name: string }[];
    };

    const noManual = GRUPOS_DE_FERRAMENTAS.flatMap((g) => g.ferramentas.map((f) => f.nome));

    expect([...noManual].sort()).toEqual(esquema.ferramentas.map((f) => f.name).sort());
  });

  it("o texto para colar é o mesmo do guia dos assistentes", () => {
    const guia = doRepositorio("docs/integracoes/assistentes.md").replaceAll("\r\n", "\n");

    expect(guia).toContain(`> ${TEXTO_DAS_INSTRUCOES}\n`);
  });

  it("diz o que pedir, o que acontece e como cada tela funciona", async () => {
    const usuario = userEvent.setup();
    render(<Manual />);

    const duvidas = screen.getByRole("region", { name: "Dúvidas" });
    await usuario.click(within(duvidas).getByText("Anotar uma dúvida"));

    expect(within(duvidas).getByText(/Fiquei com a dúvida/)).toBeVisible();
    expect(screen.getByRole("region", { name: "No app" })).toHaveTextContent("Desfazer");
  });

  it("copia o texto das instruções", async () => {
    const usuario = userEvent.setup();
    render(<Manual />);

    await usuario.click(screen.getByRole("button", { name: "Copiar texto" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Copiado.");
    expect(await navigator.clipboard.readText()).toBe(TEXTO_DAS_INSTRUCOES);
  });
});
