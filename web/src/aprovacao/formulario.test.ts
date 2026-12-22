import { describe, expect, it } from "vitest";

import { contarPendentes, montarProposta } from "./formulario";

const linha = (chave: number, frente: string, verso: string) => ({ chave, frente, verso });

describe("montarProposta", () => {
  it("limpa espaços, ignora linhas em branco e deixa a área vazia como nula", () => {
    expect(
      montarProposta("  Heap ", "  ", [linha(0, " O que é? ", " Uma árvore. "), linha(1, "", " ")]),
    ).toEqual({
      ok: true,
      proposta: { nome: "Heap", area: null, cards: [{ frente: "O que é?", verso: "Uma árvore." }] },
    });
  });

  it("aceita conceito sem cards", () => {
    expect(montarProposta("Fila", "Estruturas", [])).toEqual({
      ok: true,
      proposta: { nome: "Fila", area: "Estruturas", cards: [] },
    });
  });

  it("exige nome", () => {
    expect(montarProposta("  ", "", [])).toEqual({ ok: false, erro: "Dê um nome ao conceito." });
  });

  it("card com só um lado preenchido é recusado", () => {
    expect(montarProposta("Heap", "", [linha(0, "frente", " ")])).toEqual({
      ok: false,
      erro: "Cada card precisa de frente e verso.",
    });
  });
});

describe("contarPendentes", () => {
  it("conta cada conceito proposto e cada card proposto", () => {
    expect(
      contarPendentes([
        { situacao: "proposto", cards: [{}, {}] },
        { situacao: "aprovado", cards: [{}] },
        { situacao: "proposto", cards: [] },
      ]),
    ).toBe(5);
    expect(contarPendentes([])).toBe(0);
  });
});
