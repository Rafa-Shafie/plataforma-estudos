import { afterEach, describe, expect, it } from "vitest";

import { aplicarTema, guardarTema, temaGuardado } from "./tema";

describe("tema", () => {
  afterEach(() => {
    localStorage.clear();
    aplicarTema(null);
  });

  it("sem escolha, não marca nada e segue o aparelho", () => {
    aplicarTema(temaGuardado());
    expect(temaGuardado()).toBeNull();
    expect(document.documentElement.dataset.tema).toBeUndefined();
  });

  it("guarda a escolha e a aplica na página", () => {
    guardarTema("claro");
    expect(temaGuardado()).toBe("claro");
    expect(document.documentElement.dataset.tema).toBe("claro");
  });
});
