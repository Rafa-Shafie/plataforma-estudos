import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ErroDaApi } from "../api/cliente";
import { ApiFalsa, umProgresso } from "../teste/apiFalsa";
import { Progresso } from "./Progresso";

const medido = {
  acertos: 4,
  respostas: 5,
  percentual: 80,
  faixa: "mais_ou_menos" as const,
};

const COM_DADOS = umProgresso({
  volumes: {
    hoje: { respostas: 8, cards: 6, novos: 3 },
    semana: { respostas: 20, cards: 15, novos: 9 },
    mes: { respostas: 41, cards: 30, novos: 22 },
    ano: { respostas: 41, cards: 30, novos: 22 },
  },
  ultimos_dias: [
    { dia: "2026-12-13", respostas: 12, cards: 10 },
    { dia: "2026-12-14", respostas: 8, cards: 6 },
  ],
  notas: { errei: 1, dificil: 1, bom: 2, facil: 1 },
  geral: medido,
  areas: [{ area: "Redes", aproveitamento: medido }],
  conceitos: [
    {
      conceito_id: "c1",
      nome: "TCP",
      area: "Redes",
      aproveitamento: { acertos: 1, respostas: 2, percentual: 50, faixa: "dados_insuficientes" },
    },
  ],
  confianca: [{ confianca: "certeza", aproveitamento: medido }],
  sem_confianca: 2,
  achava_que_sabia: {
    total: 1,
    itens: [
      {
        card_id: "k1",
        frente: "O que é o three-way handshake?",
        conceito: "TCP",
        dia: "2026-12-14",
        confianca: "certeza",
        nota: "errei",
      },
    ],
  },
});

function comProgresso(progresso = COM_DADOS) {
  const api = new ApiFalsa([]);
  api.progresso = progresso;
  return api;
}

describe("Progresso", () => {
  it("mostra quanto foi revisado hoje, na semana, no mês e no ano", async () => {
    render(<Progresso api={comProgresso()} />);

    const hoje = await screen.findByRole("group", { name: "Hoje" });
    expect(hoje).toHaveTextContent("8 respostas");
    expect(hoje).toHaveTextContent("6 cards");
    expect(hoje).toHaveTextContent("3 de 10 novos");
    expect(screen.getByRole("group", { name: "Semana" })).toHaveTextContent("20 respostas");
    expect(screen.getByRole("group", { name: "Ano" })).toHaveTextContent("22 novos");
  });

  it("mostra um dia do gráfico por vez, começando pelo último", async () => {
    const usuario = userEvent.setup();
    render(<Progresso api={comProgresso()} />);

    expect(await screen.findByText("14/12: 8 respostas, 6 cards")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "13/12: 12 respostas, 10 cards" }));

    expect(screen.getByText("13/12: 12 respostas, 10 cards")).toBeInTheDocument();
  });

  it("diz como foi em cada área, conceito e grau de confiança, com a faixa por escrito", async () => {
    render(<Progresso api={comProgresso()} />);

    const areas = await screen.findByRole("region", { name: "Por área" });
    expect(areas).toHaveTextContent("Redes");
    expect(areas).toHaveTextContent("80% · 4 de 5");
    expect(areas).toHaveTextContent("Mais ou menos");
    expect(screen.getByRole("region", { name: "Por conceito" })).toHaveTextContent(
      "Dados insuficientes",
    );
    const confianca = screen.getByRole("region", { name: "Confiança" });
    expect(confianca).toHaveTextContent("Certeza");
    expect(confianca).toHaveTextContent("2 sem marca");
    // Errar no chute é o esperado: a confiança mostra o acerto, sem julgar de bem a mal.
    expect(confianca).toHaveTextContent("80% · 4 de 5");
    expect(confianca).not.toHaveTextContent("Mais ou menos");
    const sabia = screen.getByRole("region", { name: "Achava que sabia (1)" });
    expect(within(sabia).getByText("O que é o three-way handshake?")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Achava que não (0)" })).toHaveTextContent("Nenhum");
  });

  it("chama para a retrospectiva só enquanto ela está aberta", async () => {
    const { unmount } = render(<Progresso api={comProgresso()} />);
    await screen.findByRole("group", { name: "Hoje" });
    expect(screen.queryByRole("link", { name: /retrospectiva/i })).not.toBeInTheDocument();
    unmount();

    render(<Progresso api={comProgresso({ ...COM_DADOS, retrospectiva_do_ano: 2026 })} />);

    expect(await screen.findByRole("link", { name: /retrospectiva de 2026/i })).toHaveAttribute(
      "href",
      "#/progresso/retrospectiva",
    );
  });

  it("começa no mês e busca de novo quando o período muda", async () => {
    const api = comProgresso();
    const usuario = userEvent.setup();
    render(<Progresso api={api} />);
    await screen.findByRole("group", { name: "Hoje" });

    await usuario.click(screen.getByRole("button", { name: "Tudo" }));

    expect(api.recortes).toEqual(["mes", "tudo"]);
    expect(screen.getByRole("button", { name: "Tudo" })).toHaveAttribute("aria-pressed", "true");
  });

  it("sem resposta no período, diz isso em vez de mostrar zeros por área", async () => {
    render(<Progresso api={comProgresso(umProgresso())} />);

    expect(await screen.findByText("Nada respondido neste período.")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Por área" })).not.toBeInTheDocument();
  });

  it("sem servidor, mostra o erro", async () => {
    const api = new ApiFalsa([]);
    api.progresso = new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?");
    render(<Progresso api={api} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não consegui falar");
  });
});

describe("pré-requisitos com dificuldade", () => {
  it("lista com as contagens e quem depende de cada um", async () => {
    const api = new ApiFalsa([]);
    api.comDificuldade = [
      { conceito_id: "c2", nome: "Heap", errei: 2, dificil: 1, base_para: ["Heapsort"] },
    ];
    render(<Progresso api={api} />);

    expect(await screen.findByRole("link", { name: "Heap" })).toBeInTheDocument();
    expect(screen.getByText("2 errei · 1 difícil · base para Heapsort")).toBeInTheDocument();
  });
});
