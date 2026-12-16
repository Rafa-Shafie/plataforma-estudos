import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ApiFalsa, umaTentativa, umCadernoDeErros } from "../teste/apiFalsa";
import { Erros } from "./Erros";

describe("Erros", () => {
  it("mostra o padrão, os tipos e onde mais erra", async () => {
    const api = new ApiFalsa([]);
    api.caderno = umCadernoDeErros({
      questoes: 5,
      erros: 4,
      tipos: [
        { tipo: "confusao", erros: 3 },
        { tipo: null, erros: 1 },
      ],
      padroes: [{ tipo: "confusao", conceitos: ["DNS", "TCP", "UDP"], erros: 3 }],
      conceitos: [{ conceito_id: "c1", nome: "TCP", questoes: 2, erros: 2 }],
    });
    render(<Erros api={api} />);

    const padroes = await screen.findByRole("region", { name: "Padrões de erro" });
    expect(within(padroes).getByText("3 erros em DNS, TCP, UDP")).toBeInTheDocument();
    expect(screen.getByText(/4 erros em 5 questões/)).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Por tipo" })).toHaveTextContent("Sem tipo: 1");
    expect(screen.getByRole("region", { name: "Onde você mais erra" })).toHaveTextContent("TCP");
  });

  it("descarta uma questão confirmada só no segundo toque", async () => {
    const api = new ApiFalsa([]);
    api.tentativas = [umaTentativa("t1", { situacao: "confirmada" })];
    const usuario = userEvent.setup();
    render(<Erros api={api} />);

    await usuario.click(await screen.findByText("Lista: Lista 2 · 10/12"));
    await usuario.click(screen.getByRole("button", { name: "Descartar da questão 1" }));
    expect(api.acoes).toEqual([]);
    await usuario.click(screen.getByRole("button", { name: "Confirmar descarte da questão 1" }));

    expect(api.acoes).toEqual(["descartarTentativa:t1"]);
  });

  it("vazio, explica como o caderno se enche", async () => {
    render(<Erros api={new ApiFalsa([])} />);

    expect(await screen.findByText("Nenhuma questão confirmada")).toBeInTheDocument();
  });
});
