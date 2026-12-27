import { describe, expect, it } from "vitest";

import type { EspacoComAreas } from "../api/cliente";
import { contarEspera } from "../aprovacao/formulario";
import { umaProposta, umaTentativa, umCardProposto, umEspaco } from "../teste/apiFalsa";
import { areaEDoEspaco, escolherEspaco } from "./divisao";

const TEC = umEspaco("tec", { padrao: true, areas: [{ area: "Redes", conceitos: 2 }] });
const INGLES = umEspaco("ing", { areas: [{ area: "Inglês", conceitos: 1 }] });
const TODOS = [TEC, INGLES];

describe("a divisão das áreas", () => {
  it("cada área é de um espaço só", () => {
    expect(areaEDoEspaco(TODOS, INGLES, "Inglês")).toBe(true);
    expect(areaEDoEspaco(TODOS, TEC, "Inglês")).toBe(false);
    expect(areaEDoEspaco(TODOS, TEC, "Redes")).toBe(true);
  });

  it("área desconhecida e falta de área são do padrão", () => {
    for (const area of ["Nunca vista", null]) {
      expect(areaEDoEspaco(TODOS, TEC, area)).toBe(true);
      expect(areaEDoEspaco(TODOS, INGLES, area)).toBe(false);
    }
  });

  it("volta ao padrão se o espaço guardado não existe mais", () => {
    expect(escolherEspaco(TODOS, "ing")).toBe(INGLES);
    expect(escolherEspaco(TODOS, "sumiu")).toBe(TEC);
    expect(escolherEspaco(TODOS, null)).toBe(TEC);
    expect(escolherEspaco<EspacoComAreas>([], "ing")).toBeUndefined();
  });
});

describe("o que espera em cada espaço", () => {
  it("conta propostas pela área e resultados pela área do conceito", () => {
    const espera = {
      propostas: [
        umaProposta("p1", { area: "Inglês", cards: [umCardProposto("k1"), umCardProposto("k2")] }),
        umaProposta("p2", { area: "Redes" }),
      ],
      tentativas: [
        umaTentativa("t1", { conceito_id: "c1" }),
        umaTentativa("t2", { conceito_id: "p1" }),
        umaTentativa("t3", { conceito_id: "ninguém" }),
      ],
      conceitos: [{ id: "c1", area: "Inglês" }],
      automatica: false,
    };

    const doIngles = contarEspera(espera, (area) => areaEDoEspaco(TODOS, INGLES, area));
    const doPadrao = contarEspera(espera, (area) => areaEDoEspaco(TODOS, TEC, area));

    expect(doIngles).toBe(5);
    expect(doPadrao).toBe(2);
    expect(contarEspera(espera)).toBe(doIngles + doPadrao);
  });
});
