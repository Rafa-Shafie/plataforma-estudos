import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ErroDaApi } from "../api/cliente";
import { ApiFalsa, umaDuvida } from "../teste/apiFalsa";
import { Duvidas } from "./Duvidas";

function comDiario(...duvidas: ReturnType<typeof umaDuvida>[]) {
  const api = new ApiFalsa([]);
  api.duvidas = duvidas;
  return api;
}

const WEBHOOK = umaDuvida("d1", {
  pergunta: "Por que o webhook repete?",
  origem: "projeto",
  origem_detalhe: "automações",
});

describe("Dúvidas", () => {
  it("separa abertas de resolvidas, com a origem, o conceito e o que ele entendeu", async () => {
    const api = comDiario(
      { ...WEBHOOK, conceito: "Webhooks" },
      umaDuvida("d2", {
        pergunta: "O que é CORS?",
        resolvida_em: "2026-12-16T12:00:00Z",
        entendimento: "Quem pode chamar.",
      }),
    );
    render(<Duvidas api={api} />);

    const abertas = await screen.findByRole("region", { name: "Abertas" });
    expect(within(abertas).getByText(/Projeto: automações/)).toBeInTheDocument();
    expect(within(abertas).getByText("Webhooks")).toBeInTheDocument();
    const resolvidas = screen.getByRole("region", { name: "Resolvidas" });
    expect(
      within(resolvidas).getByText("O que você entendeu: Quem pode chamar."),
    ).toBeInTheDocument();
    expect(within(resolvidas).queryByText(/Outro/)).not.toBeInTheDocument();
  });

  it("anota uma dúvida, ligada a um conceito se ele quiser", async () => {
    const api = comDiario();
    api.conceitos = [{ id: "c1", nome: "Heap", area: null, situacao: "aprovado", nivel: null }];
    const usuario = userEvent.setup();
    render(<Duvidas api={api} />);
    expect(await screen.findByText(/Nenhuma dúvida anotada/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Anotar" })).toBeDisabled();

    await usuario.type(screen.getByLabelText("Sua dúvida"), "Por que um heap?");
    await usuario.selectOptions(screen.getByLabelText("Conceito (opcional)"), "c1");
    await usuario.click(screen.getByRole("button", { name: "Anotar" }));

    expect(await screen.findByRole("article", { name: "Por que um heap?" })).toBeInTheDocument();
    expect(api.acoes).toEqual(["anotarDuvida:Por que um heap?:c1"]);
    expect(screen.getByLabelText("Sua dúvida")).toHaveValue("");
  });

  it("avisa quando a pergunta já estava ou tinha sido descartada", async () => {
    const api = comDiario(WEBHOOK);
    api.desfechoDaProxima = "descartada";
    const usuario = userEvent.setup();
    render(<Duvidas api={api} />);

    await usuario.type(await screen.findByLabelText("Sua dúvida"), "Outra?");
    await usuario.click(screen.getByRole("button", { name: "Anotar" }));

    expect(await screen.findByRole("status")).toHaveTextContent("Você já descartou");
  });

  it("recusada pelo servidor, mostra o motivo e não perde o que ele escreveu", async () => {
    const api = comDiario();
    api.falhaAoAnotar = new ErroDaApi("O diário não guarda dado pessoal.", 422);
    const usuario = userEvent.setup();
    render(<Duvidas api={api} />);

    await usuario.type(await screen.findByLabelText("Sua dúvida"), "Meu número?");
    await usuario.click(screen.getByRole("button", { name: "Anotar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("não guarda dado pessoal");
    expect(screen.getByLabelText("Sua dúvida")).toHaveValue("Meu número?");
  });

  it("resolve com o que ele entendeu e reabre", async () => {
    const api = comDiario(WEBHOOK);
    const usuario = userEvent.setup();
    render(<Duvidas api={api} />);
    const item = await screen.findByRole("article", { name: WEBHOOK.pergunta });

    await usuario.click(within(item).getByRole("button", { name: "Resolver" }));
    await usuario.type(
      within(item).getByLabelText("O que você entendeu (opcional)"),
      "Reenvia sem resposta.",
    );
    await usuario.click(within(item).getByRole("button", { name: "Marcar como resolvida" }));

    const resolvidas = await screen.findByRole("region", { name: "Resolvidas" });
    await usuario.click(within(resolvidas).getByRole("button", { name: "Reabrir" }));

    const abertas = await screen.findByRole("region", { name: "Abertas" });
    expect(
      within(abertas).getByText("Você tinha escrito: Reenvia sem resposta."),
    ).toBeInTheDocument();
    expect(api.acoes).toEqual(["resolverDuvida:d1:Reenvia sem resposta.", "reabrirDuvida:d1"]);
  });

  it("descarta só depois de confirmar, e dá para desfazer", async () => {
    const api = comDiario(WEBHOOK);
    const usuario = userEvent.setup();
    render(<Duvidas api={api} />);
    const item = await screen.findByRole("article", { name: WEBHOOK.pergunta });

    await usuario.click(within(item).getByRole("button", { name: "Descartar" }));
    await usuario.click(within(item).getByRole("button", { name: "Cancelar" }));
    expect(api.acoes).toEqual([]);

    await usuario.click(within(item).getByRole("button", { name: "Descartar" }));
    await usuario.click(within(item).getByRole("button", { name: "Confirmar descarte" }));
    expect(await screen.findByText("Descartadas (1)")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.queryByRole("article", { name: WEBHOOK.pergunta })).not.toBeInTheDocument();
    });

    await usuario.click(screen.getByRole("button", { name: "Desfazer" }));
    expect(await screen.findByRole("article", { name: WEBHOOK.pergunta })).toBeInTheDocument();
    expect(api.acoes).toEqual(["descartarDuvida:d1", "restaurarDuvida:d1"]);
  });

  it("sem servidor, mostra o erro", async () => {
    const api = new ApiFalsa([]);
    api.duvidas = new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?");
    render(<Duvidas api={api} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não consegui falar");
  });
});
