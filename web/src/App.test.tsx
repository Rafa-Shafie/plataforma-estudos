import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";

import { App } from "./App";
import { ApiFalsa, umaAutomacao, umaProposta, umCardProposto } from "./teste/apiFalsa";

afterEach(() => {
  window.location.hash = "";
});

describe("App", () => {
  it("abre na revisão e mostra quantas decisões esperam na aba Aprovar", async () => {
    const api = new ApiFalsa([umaProposta("c1", { cards: [umCardProposto("k1")] })]);
    render(<App api={api} />);

    expect(await screen.findByRole("heading", { name: "Revisão" })).toBeInTheDocument();
    expect(await screen.findByLabelText("2 esperando")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Revisar" })).toHaveAttribute("aria-current", "page");
  });

  it("com a aprovação automática, o retido não acende o contador (ADR 0060)", async () => {
    const retido = { ...umCardProposto("k1"), retido_por: "Parecido com outro." };
    const api = new ApiFalsa([umaProposta("c1", { cards: [retido] })]);
    api.automacao = umaAutomacao({ ligada: true });
    render(<App api={api} />);

    await screen.findByRole("heading", { name: "Revisão" });
    expect(screen.queryByLabelText(/esperando/)).not.toBeInTheDocument();
  });

  it("as abas trocam de tela pelo endereço", async () => {
    const usuario = userEvent.setup();
    render(<App api={new ApiFalsa([])} />);
    await screen.findByRole("heading", { name: "Revisão" });

    await usuario.click(screen.getByRole("link", { name: "Aprovar" }));

    expect(await screen.findByRole("heading", { name: "Aprovação" })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/aprovar");
    expect(screen.queryByLabelText(/esperando/)).not.toBeInTheDocument();

    await usuario.click(screen.getByRole("link", { name: "Revisar" }));
    expect(await screen.findByRole("heading", { name: "Revisão" })).toBeInTheDocument();
  });

  it("a aba Aprender abre a fila pelo endereço", async () => {
    const usuario = userEvent.setup();
    render(<App api={new ApiFalsa([])} />);
    await screen.findByRole("heading", { name: "Revisão" });

    await usuario.click(screen.getByRole("link", { name: "Aprender" }));

    expect(await screen.findByRole("heading", { name: "Aprender" })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/aprender");
  });

  it("dentro de Aprender, a chave leva às dúvidas e volta", async () => {
    window.location.hash = "#/aprender";
    const usuario = userEvent.setup();
    render(<App api={new ApiFalsa([])} />);

    await usuario.click(await screen.findByRole("link", { name: "Dúvidas" }));

    expect(await screen.findByLabelText("Sua dúvida")).toBeInTheDocument();
    expect(window.location.hash).toBe("#/aprender/duvidas");
    expect(screen.getByRole("link", { name: "Aprender" })).toHaveAttribute("aria-current", "page");

    await usuario.click(screen.getByRole("link", { name: "Para estudar" }));
    expect(await screen.findByText("A fila está vazia")).toBeInTheDocument();
  });

  it("dentro de Progresso, a chave leva aos erros", async () => {
    window.location.hash = "#/progresso";
    const usuario = userEvent.setup();
    render(<App api={new ApiFalsa([])} />);

    await usuario.click(await screen.findByRole("link", { name: "Erros" }));

    expect(await screen.findByText("Nenhuma questão confirmada")).toBeInTheDocument();
    expect(window.location.hash).toBe("#/progresso/erros");
  });

  it("o ? abre o manual", async () => {
    const usuario = userEvent.setup();
    render(<App api={new ApiFalsa([])} />);
    await screen.findByRole("heading", { name: "Revisão" });

    await usuario.click(screen.getByRole("link", { name: "Manual" }));

    expect(await screen.findByRole("heading", { name: "Manual" })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/manual");
  });

  it("um endereço com #/aprovar abre direto na aprovação", async () => {
    window.location.hash = "#/aprovar";
    render(<App api={new ApiFalsa([])} />);

    expect(await screen.findByRole("heading", { name: "Aprovação" })).toBeInTheDocument();
  });

  it("a aba Progresso abre pelo endereço", async () => {
    const usuario = userEvent.setup();
    render(<App api={new ApiFalsa([])} />);
    await screen.findByRole("heading", { name: "Revisão" });

    await usuario.click(screen.getByRole("link", { name: "Progresso" }));

    expect(await screen.findByRole("heading", { name: "Progresso" })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/progresso");
  });

  it("a retrospectiva abre dentro da aba Progresso", async () => {
    window.location.hash = "#/progresso/retrospectiva";
    render(<App api={new ApiFalsa([])} />);

    expect(await screen.findByRole("heading", { name: "Retrospectiva 2026" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Progresso" })).toHaveAttribute("aria-current", "page");
  });

  it("a aba Conceitos abre a lista e a página de um conceito pelo endereço", async () => {
    const api = new ApiFalsa([]);
    api.conceitos = [
      { id: "c1", nome: "Heap", area: "Árvores", situacao: "aprovado", nivel: null },
    ];
    const usuario = userEvent.setup();
    render(<App api={api} />);
    await screen.findByRole("heading", { name: "Revisão" });

    await usuario.click(screen.getByRole("link", { name: "Conceitos" }));
    await usuario.click(await screen.findByRole("link", { name: "Heap" }));

    expect(await screen.findByRole("heading", { name: "Heap" })).toBeInTheDocument();
    expect(window.location.hash).toBe("#/conceitos/c1");
    expect(screen.getByRole("link", { name: "Conceitos" })).toHaveAttribute("aria-current", "page");
  });
});
