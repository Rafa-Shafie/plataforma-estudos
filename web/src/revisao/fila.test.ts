import { describe, expect, it } from "vitest";

import type { CardParaRevisar, Sessao } from "../api/cliente";
import { descreverEspera, estadoInicial, reduzir, type Acao, type Estado } from "./fila";

function umCard(frente: string, eNovo = false): CardParaRevisar {
  return {
    card_id: `id-${frente}`,
    conceito_id: "conceito",
    conceito: "Heap",
    frente,
    verso: `verso de ${frente}`,
    e_novo: eNovo,
    tipo: "pergunta_resposta",
    previa: { errei: 60, dificil: 600, bom: 259_200, facil: 691_200 },
  };
}

function umaSessao(parcial: Partial<Sessao> = {}): Sessao {
  return {
    dia_de_estudo: "2026-12-02",
    vencidos: [],
    novos: [],
    aquecimento: [],
    aguardando: 0,
    proximo_vencimento: null,
    novos_hoje: 0,
    meta_de_novos: 10,
    ha_mais_novos: false,
    ...parcial,
  };
}

function aplicar(estado: Estado, ...acoes: Acao[]): Estado {
  return acoes.reduce(reduzir, estado);
}

const carregada = (sessao: Sessao): Acao => ({ tipo: "sessao-carregada", sessao });

describe("reduzir", () => {
  describe("desfeito (ADR 0032)", () => {
    it("com a fila na tela, o card volta ao começo, escondido, e o feito diminui", () => {
      const estado = aplicar(
        estadoInicial,
        carregada(umaSessao({ vencidos: [umCard("a"), umCard("b")] })),
        { tipo: "revelar" },
        { tipo: "enviando" },
        { tipo: "respondido", nota: "bom" },
        { tipo: "revelar" },
        { tipo: "desfeito", card: umCard("a") },
      );

      expect(estado.fase).toBe("revisando");
      if (estado.fase !== "revisando") return;
      expect(estado.fila.map((c) => c.frente)).toEqual(["a", "b"]);
      expect(estado.revelado).toBe(false);
      expect(estado.confianca).toBeNull();
      expect(estado.feitos).toBe(0);
    });

    it("não repete o card se ele já estava na fila", () => {
      const estado = aplicar(
        estadoInicial,
        carregada(umaSessao({ vencidos: [umCard("b"), umCard("a")] })),
        { tipo: "desfeito", card: umCard("a") },
      );

      if (estado.fase !== "revisando") throw new Error("devia estar revisando");
      expect(estado.fila.map((c) => c.frente)).toEqual(["a", "b"]);
    });

    it("um card novo desfeito deixa de contar nos novos de hoje", () => {
      const estado = aplicar(
        estadoInicial,
        carregada(umaSessao({ novos: [umCard("n", true)], novos_hoje: 3 })),
        { tipo: "desfeito", card: umCard("n", true) },
      );

      if (estado.fase !== "revisando") throw new Error("devia estar revisando");
      expect(estado.novos.hoje).toBe(2);
    });

    it("sem fila na tela, recarrega a sessão e põe o card na frente", () => {
      const fim = aplicar(estadoInicial, carregada(umaSessao()));

      const recarregando = reduzir(fim, { tipo: "desfeito", card: umCard("a") });

      expect(recarregando.fase).toBe("carregando");
      const depois = reduzir(
        recarregando,
        carregada(umaSessao({ vencidos: [umCard("x"), umCard("a")] })),
      );
      if (depois.fase !== "revisando") throw new Error("devia estar revisando");
      expect(depois.fila.map((c) => c.frente)).toEqual(["a", "x"]);
    });

    it("o feito nunca fica negativo", () => {
      const fim = aplicar(estadoInicial, carregada(umaSessao()));

      expect(reduzir(fim, { tipo: "desfeito", card: umCard("a") }).feitos).toBe(0);
    });
  });

  it("põe os vencidos antes dos novos, como o servidor mandou", () => {
    const estado = aplicar(
      estadoInicial,
      carregada(umaSessao({ vencidos: [umCard("v")], novos: [umCard("n", true)] })),
    );

    expect(estado.fase).toBe("revisando");
    if (estado.fase !== "revisando") return;
    expect(estado.fila.map((card) => card.frente)).toEqual(["v", "n"]);
    expect(estado.revelado).toBe(false);
  });

  it("sem cards e com cards aguardando, espera pelo próximo", () => {
    const estado = aplicar(
      estadoInicial,
      carregada(umaSessao({ aguardando: 2, proximo_vencimento: "2026-12-02T12:10:00-03:00" })),
    );

    expect(estado).toEqual({
      fase: "aguardando",
      quantos: 2,
      proximo: new Date("2026-12-02T15:10:00Z"),
      novos: { hoje: 0, meta: 10, haMais: false },
      feitos: 0,
    });
  });

  it("sem cards e sem nada aguardando, terminou", () => {
    expect(aplicar(estadoInicial, carregada(umaSessao()))).toEqual({
      fase: "fim",
      novos: { hoje: 0, meta: 10, haMais: false },
      feitos: 0,
    });
  });

  it("só aceita nota depois de revelar o verso", () => {
    const antes = aplicar(estadoInicial, carregada(umaSessao({ vencidos: [umCard("a")] })));

    expect(reduzir(antes, { tipo: "enviando" })).toBe(antes);
    const revelado = reduzir(antes, { tipo: "revelar" });
    expect(reduzir(revelado, { tipo: "enviando" })).toMatchObject({ enviando: true });
  });

  it("depois da resposta gravada, passa ao próximo card e conta um feito", () => {
    const estado = aplicar(
      estadoInicial,
      carregada(umaSessao({ vencidos: [umCard("a"), umCard("b")] })),
      { tipo: "revelar" },
      { tipo: "enviando" },
      { tipo: "respondido", nota: "bom" },
    );

    expect(estado).toMatchObject({
      fase: "revisando",
      revelado: false,
      enviando: false,
      feitos: 1,
    });
    if (estado.fase !== "revisando") return;
    expect(estado.fila.map((card) => card.frente)).toEqual(["b"]);
  });

  it("quando a fila acaba, pergunta de novo ao servidor", () => {
    const estado = aplicar(
      estadoInicial,
      carregada(umaSessao({ vencidos: [umCard("a")] })),
      { tipo: "revelar" },
      { tipo: "enviando" },
      { tipo: "respondido", nota: "bom" },
    );

    expect(estado).toEqual({ fase: "carregando", feitos: 1 });
  });

  it("se a resposta falhar, o card fica e o erro aparece", () => {
    const estado = aplicar(
      estadoInicial,
      carregada(umaSessao({ vencidos: [umCard("a")] })),
      { tipo: "revelar" },
      { tipo: "enviando" },
      { tipo: "falhou-ao-responder", mensagem: "sem rede" },
    );

    expect(estado).toMatchObject({
      fase: "revisando",
      revelado: true,
      enviando: false,
      erro: "sem rede",
    });
  });

  it("uma resposta que chega sem envio pendente é ignorada", () => {
    const revelado = aplicar(
      estadoInicial,
      carregada(umaSessao({ vencidos: [umCard("a"), umCard("b")] })),
      { tipo: "revelar" },
    );

    expect(reduzir(revelado, { tipo: "respondido", nota: "bom" })).toBe(revelado);
  });

  it("recarregar não interrompe uma revisão em andamento", () => {
    const revisando = aplicar(estadoInicial, carregada(umaSessao({ vencidos: [umCard("a")] })));
    const fim = aplicar(estadoInicial, carregada(umaSessao()));

    expect(reduzir(revisando, { tipo: "recarregar" })).toBe(revisando);
    expect(reduzir(fim, { tipo: "recarregar" })).toEqual({ fase: "carregando", feitos: 0 });
  });

  it("uma falha ao carregar guarda a mensagem e a contagem", () => {
    const estado = aplicar(
      { fase: "fim", novos: { hoje: 0, meta: 10, haMais: false }, feitos: 3 },
      { tipo: "recarregar" },
      { tipo: "falhou-ao-carregar", mensagem: "fora do ar" },
    );

    expect(estado).toEqual({ fase: "falha", mensagem: "fora do ar", feitos: 3 });
  });
});

describe("descreverEspera", () => {
  const agora = new Date("2026-12-02T15:04:00Z"); // 12:04 em São Paulo

  it("um card: diz a hora e quanto falta", () => {
    expect(descreverEspera(1, new Date("2026-12-02T15:10:00Z"), agora)).toBe(
      "Falta 1 card, que volta às 12:10 (daqui a 6 min).",
    );
  });

  it("vários cards: fala do próximo", () => {
    expect(descreverEspera(3, new Date("2026-12-02T15:10:00Z"), agora)).toBe(
      "Faltam 3 cards. O próximo volta às 12:10 (daqui a 6 min).",
    );
  });

  it("arredonda para cima e nunca diz zero minuto", () => {
    expect(descreverEspera(1, new Date("2026-12-02T15:04:20Z"), agora)).toContain("daqui a 1 min");
    expect(descreverEspera(1, new Date("2026-12-02T15:03:00Z"), agora)).toContain("daqui a 1 min");
  });

  it("acima de uma hora, conta em horas", () => {
    expect(descreverEspera(1, new Date("2026-12-02T16:34:00Z"), agora)).toContain(
      "daqui a 1 h 30 min",
    );
    expect(descreverEspera(1, new Date("2026-12-02T17:04:00Z"), agora)).toContain("daqui a 2 h)");
  });
});
