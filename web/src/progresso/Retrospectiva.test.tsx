import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ErroDaApi } from "../api/cliente";
import { ApiFalsa, umaRetrospectiva } from "../teste/apiFalsa";
import { Retrospectiva } from "./Retrospectiva";

const bem = { acertos: 9, respostas: 10, percentual: 90, faixa: "bem" as const };
const mal = { acertos: 2, respostas: 8, percentual: 25, faixa: "mal" as const };

const MESES = Array.from({ length: 12 }, (_, i) => ({ mes: i + 1, respostas: 0, cards: 0 }));
MESES[0] = { mes: 1, respostas: 12, cards: 9 };
MESES[11] = { mes: 12, respostas: 30, cards: 20 };

const DO_ANO = umaRetrospectiva({
  ano: 2026,
  em_epoca: true,
  volume: { respostas: 42, cards: 25, novos: 22 },
  dias_com_revisao: 17,
  primeiro_dia: "2026-01-05",
  ultimo_dia: "2026-12-14",
  meses: MESES,
  geral: { acertos: 11, respostas: 18, percentual: 61, faixa: "mais_ou_menos" },
  onde_foi_melhor: [{ area: "Árvores", aproveitamento: bem }],
  pede_atencao: [{ area: "Redes", aproveitamento: mal }],
  conceitos_revisados: 7,
  confianca: [{ confianca: "certeza", aproveitamento: bem }],
  achava_que_sabia: 3,
  achava_que_nao: 2,
});

function comRetrospectiva(retrospectiva = DO_ANO) {
  const api = new ApiFalsa([]);
  api.retrospectiva = retrospectiva;
  return api;
}

describe("Retrospectiva", () => {
  it("resume o ano: respostas, cards, novos e dias com revisão", async () => {
    render(<Retrospectiva api={comRetrospectiva()} />);

    expect(await screen.findByRole("heading", { name: "Retrospectiva 2026" })).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Respostas" })).toHaveTextContent("42");
    expect(screen.getByRole("group", { name: "Cards diferentes" })).toHaveTextContent("25");
    expect(screen.getByRole("group", { name: "Cards novos" })).toHaveTextContent("22");
    const dias = screen.getByRole("group", { name: "Dias com revisão" });
    expect(dias).toHaveTextContent("17");
    expect(dias).toHaveTextContent("de 05/01 a 14/12");
  });

  it("mostra um mês por vez, começando pelo último", async () => {
    const usuario = userEvent.setup();
    render(<Retrospectiva api={comRetrospectiva()} />);

    expect(await screen.findByText("dezembro: 30 respostas, 20 cards")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "janeiro: 12 respostas, 9 cards" }));

    expect(screen.getByText("janeiro: 12 respostas, 9 cards")).toBeInTheDocument();
  });

  it("separa onde foi melhor de onde pede atenção, com a faixa por escrito", async () => {
    render(<Retrospectiva api={comRetrospectiva()} />);

    const melhor = await screen.findByRole("region", { name: "Onde foi melhor" });
    expect(melhor).toHaveTextContent("Árvores");
    expect(melhor).toHaveTextContent("Bem");
    const atencao = screen.getByRole("region", { name: "Onde pede atenção" });
    expect(atencao).toHaveTextContent("Redes");
    expect(atencao).toHaveTextContent("Mal");
  });

  it("diz quantas vezes a confiança enganou nos dois sentidos", async () => {
    render(<Retrospectiva api={comRetrospectiva()} />);

    const confianca = await screen.findByRole("region", { name: "A confiança no ano" });
    expect(confianca).toHaveTextContent("Achava que sabia e errou: 3");
    expect(confianca).toHaveTextContent("Achava que não e acertou: 2");
    expect(within(confianca).getByText("Certeza")).toBeInTheDocument();
  });

  it("sem área em faixa bem ou mal, explica o porquê em vez de listar vazio", async () => {
    const api = comRetrospectiva(
      umaRetrospectiva({ ...DO_ANO, onde_foi_melhor: [], pede_atencao: [] }),
    );
    render(<Retrospectiva api={api} />);

    const melhor = await screen.findByRole("region", { name: "Onde foi melhor" });
    expect(melhor).toHaveTextContent("Nenhuma área chegou a “bem” com 5 respostas");
  });

  it("fora da época, avisa que é o ano até agora", async () => {
    render(
      <Retrospectiva api={comRetrospectiva(umaRetrospectiva({ ...DO_ANO, em_epoca: false }))} />,
    );

    expect(await screen.findByText(/aparece de 15\/12 a 15\/01/)).toBeInTheDocument();
  });

  it("ano sem resposta, diz isso", async () => {
    render(<Retrospectiva api={comRetrospectiva(umaRetrospectiva({ ano: 2026 }))} />);

    expect(await screen.findByText("Nada respondido em 2026.")).toBeInTheDocument();
  });

  it("sem servidor, mostra o erro", async () => {
    const api = new ApiFalsa([]);
    api.retrospectiva = new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?");
    render(<Retrospectiva api={api} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não consegui falar");
  });
});
