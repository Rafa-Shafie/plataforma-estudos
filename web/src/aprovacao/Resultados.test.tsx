import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiFalsa, umaTentativa } from "../teste/apiFalsa";
import { Aprovacao } from "./Aprovacao";
import { contarEspera, type Espera } from "./formulario";

const CONCEITOS = [
  { id: "c1", nome: "TCP", area: null, situacao: "aprovado" as const, nivel: null },
  { id: "c2", nome: "UDP", area: null, situacao: "aprovado" as const, nivel: null },
];

function comResultados(...tentativas: ReturnType<typeof umaTentativa>[]) {
  const api = new ApiFalsa([]);
  api.conceitos = CONCEITOS;
  api.tentativas = tentativas;
  return api;
}

describe("Resultados para confirmar", () => {
  it("agrupa por lista, conta como pendência e confirma as que dá", async () => {
    const api = comResultados(
      umaTentativa("t1"),
      umaTentativa("t2", { questao: 2 }),
      umaTentativa("t3", { questao: 3, conceito_aprovado: false, conceito: "DNS" }),
    );
    const aoCarregar = vi.fn<(espera: Espera) => void>();
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} aoCarregar={aoCarregar} />);

    const lista = await screen.findByRole("region", { name: "Lista: Lista 2 · 10/12" });
    expect(aoCarregar.mock.calls.map(([espera]) => contarEspera(espera)).at(-1)).toBe(3);
    expect(screen.queryByText("Nada esperando você")).not.toBeInTheDocument();
    const terceira = within(lista).getByRole("article", { name: "Questão 3" });
    expect(within(terceira).getByRole("button", { name: "Confirmar" })).toBeDisabled();
    expect(within(terceira).getByText(/Aprove o conceito “DNS”/)).toBeInTheDocument();

    await usuario.click(within(lista).getByRole("button", { name: "Confirmar 2 questões" }));

    expect(api.acoes).toContain("confirmarTentativas:t1,t2");
  });

  it("corrige o resultado e, se acertou, tira o tipo de erro", async () => {
    const api = comResultados(umaTentativa("t1"));
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const questao = await screen.findByRole("article", { name: "Questão 1" });

    await usuario.selectOptions(within(questao).getByLabelText("Resultado"), "acertei");

    expect(api.acoes).toEqual([
      'corrigirTentativa:t1:{"conceito_id":"c1","acertou":true,"tipo_de_erro":null}',
    ]);
  });

  it("descarta e restaura", async () => {
    const api = comResultados(umaTentativa("t1"));
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const questao = await screen.findByRole("article", { name: "Questão 1" });

    await usuario.click(within(questao).getByRole("button", { name: "Descartar" }));
    await usuario.click(await screen.findByText("Resultados descartados (1)"));
    await usuario.click(screen.getByRole("button", { name: "Restaurar Lista 2, questão 1" }));

    expect(await screen.findByRole("article", { name: "Questão 1" })).toBeInTheDocument();
    expect(api.acoes).toEqual(["descartarTentativa:t1", "restaurarTentativa:t1"]);
  });
});
