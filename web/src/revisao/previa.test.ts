import { describe, expect, it } from "vitest";

import { formatarIntervalo } from "./previa";

describe("formatarIntervalo", () => {
  it.each([
    [30, "<1 min"],
    [60, "1 min"],
    [600, "10 min"],
    [59 * 60, "59 min"],
    [3_600, "1 h"],
    [5 * 3_600, "5 h"],
    [86_400, "1 d"],
    [3 * 86_400, "3 d"],
    [29 * 86_400, "29 d"],
    [45 * 86_400, "1,5 meses"],
    [30.4375 * 86_400, "1 mês"],
    [180 * 86_400, "5,9 meses"],
    [400 * 86_400, "1,1 anos"],
    [365.25 * 86_400, "1 ano"],
  ])("%d segundos viram %s", (segundos, texto) => {
    expect(formatarIntervalo(segundos)).toBe(texto);
  });

  it("não escreve 60 min nem 24 h: passa para a unidade seguinte", () => {
    expect(formatarIntervalo(3_599)).toBe("1 h");
    expect(formatarIntervalo(86_399)).toBe("1 d");
  });
});
