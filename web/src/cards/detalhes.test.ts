import { describe, expect, it } from "vitest";

import { embaralhar, montarDetalhes, rascunhoDe, type Rascunho } from "./detalhes";

const RASCUNHO: Rascunho = {
  alternativas: ["Árvore", "Fila", "Pilha"],
  correta: 0,
  comoFunciona: "Uma chave evita repetir.",
  ondeAparece: "Pagamentos.",
};

describe("embaralhar", () => {
  it("devolve uma permutação de todas as posições", () => {
    for (const quantas of [3, 4, 5]) {
      expect([...embaralhar(quantas, "card|dia")].sort()).toEqual(
        Array.from({ length: quantas }, (_, i) => i),
      );
    }
  });

  it("é a mesma ordem para o mesmo card no mesmo dia", () => {
    expect(embaralhar(5, "card-1|Qua Dez 02 2026")).toEqual(
      embaralhar(5, "card-1|Qua Dez 02 2026"),
    );
  });

  it("muda de um dia para o outro, para a posição da certa não virar dica", () => {
    const ordens = new Set(
      Array.from({ length: 20 }, (_, dia) => embaralhar(5, `card-1|dia ${String(dia)}`).join(",")),
    );

    expect(ordens.size).toBeGreaterThan(5);
  });
});

describe("montarDetalhes", () => {
  it("pergunta e resposta não tem campos extras", () => {
    expect(montarDetalhes("pergunta_resposta", RASCUNHO)).toEqual({
      ok: true,
      detalhes: undefined,
    });
  });

  it("múltipla escolha leva as alternativas sem espaços sobrando e a posição da certa", () => {
    expect(
      montarDetalhes("multipla_escolha", {
        ...RASCUNHO,
        alternativas: [" A ", "B", "C "],
        correta: 2,
      }),
    ).toEqual({ ok: true, detalhes: { alternativas: ["A", "B", "C"], correta: 2 } });
  });

  it("recusa alternativa em branco, repetida ou a certa fora da lista", () => {
    const erro = (r: Partial<Rascunho>) => {
      const montagem = montarDetalhes("multipla_escolha", { ...RASCUNHO, ...r });
      return montagem.ok ? null : montagem.erro;
    };

    expect(erro({ alternativas: ["A", " ", "C"] })).toMatch(/em branco/);
    expect(erro({ alternativas: ["Fila", "fila ", "C"] })).toMatch(/repetir/);
    expect(erro({ correta: 3 })).toMatch(/certa/);
  });

  it("termo pede as duas camadas que faltam", () => {
    expect(montarDetalhes("termo", RASCUNHO)).toEqual({
      ok: true,
      detalhes: { como_funciona: "Uma chave evita repetir.", onde_aparece: "Pagamentos." },
    });
    expect(montarDetalhes("termo", { ...RASCUNHO, ondeAparece: " " }).ok).toBe(false);
  });
});

describe("rascunhoDe", () => {
  it("começa com três alternativas vazias quando o card não tem nenhuma", () => {
    expect(rascunhoDe(undefined).alternativas).toEqual(["", "", ""]);
  });
});
