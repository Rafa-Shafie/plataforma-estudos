import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ErroDaApi, type CardsDoConceito, type Conceito } from "../api/cliente";
import { ApiFalsa } from "../teste/apiFalsa";
import { Conceitos } from "./Conceitos";

function umConceito(id: string, nome: string, area: string | null): Conceito {
  return { id, nome, area, situacao: "aprovado", nivel: null };
}

function cards(parcial: Partial<CardsDoConceito> = {}): CardsDoConceito {
  return { cards: [], suspensos: 0, arquivados: 0, ...parcial };
}

function umaApi(): ApiFalsa {
  const api = new ApiFalsa();
  api.conceitos = [
    umConceito("c1", "Heap", "Árvores"),
    umConceito("c2", "Índice composto", "Banco de dados"),
    umConceito("c3", "Sem lugar", null),
  ];
  return api;
}

describe("lista de conceitos", () => {
  it("agrupa por área, e cada conceito leva à página dele", async () => {
    render(<Conceitos api={umaApi()} conceitoId={null} />);

    const arvores = await screen.findByRole("region", { name: "Árvores" });
    expect(within(arvores).getByRole("link", { name: "Heap" })).toHaveAttribute(
      "href",
      "#/conceitos/c1",
    );
    expect(screen.getByRole("region", { name: "Sem área" })).toBeInTheDocument();
  });

  it("mostra quantos cards cada conceito tem", async () => {
    const api = umaApi();
    api.cardsPorConceito = [{ conceito_id: "c1", total: 3 }];
    render(<Conceitos api={api} conceitoId={null} />);

    const arvores = await screen.findByRole("region", { name: "Árvores" });
    await within(arvores).findByText("3 cards");
    expect(screen.getAllByText("0 cards")).toHaveLength(2);
  });

  it("busca por nome e área, sem ligar para acento nem maiúscula", async () => {
    const usuario = userEvent.setup();
    render(<Conceitos api={umaApi()} conceitoId={null} />);
    const busca = await screen.findByRole("searchbox", { name: /buscar/i });

    await usuario.type(busca, "indice BANCO");

    expect(screen.getByRole("link", { name: "Índice composto" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Heap" })).not.toBeInTheDocument();

    await usuario.type(busca, " nada");
    expect(screen.getByText("Nenhum conceito com essa busca.")).toBeInTheDocument();
  });

  it("sem conceito aprovado, diz o que fazer", async () => {
    render(<Conceitos api={new ApiFalsa()} conceitoId={null} />);

    expect(await screen.findByText(/nenhum conceito aprovado ainda/i)).toBeInTheDocument();
  });
});

describe("página do conceito", () => {
  it("mostra as perguntas e esconde a resposta até ele pedir", async () => {
    const api = umaApi();
    api.cardsDoConceito = cards({
      cards: [
        {
          id: "k1",
          frente: "O que é um heap?",
          verso: "Uma árvore.",
          situacao: "ativo",
          tipo: "pergunta_resposta",
        },
        {
          id: "k2",
          frente: "Custo de inserir?",
          verso: "O(log n).",
          situacao: "proposto",
          tipo: "pergunta_resposta",
        },
      ],
      suspensos: 1,
      arquivados: 2,
    });
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" />);

    expect(await screen.findByRole("heading", { name: "Heap" })).toBeInTheDocument();
    expect(await screen.findByText("O que é um heap?")).toBeInTheDocument();
    expect(screen.queryByText("Uma árvore.")).not.toBeInTheDocument();
    expect(screen.getByText("esperando aprovação")).toBeInTheDocument();
    expect(screen.getByText(/fora desta lista: 1 suspenso e 2 no arquivo/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /conceitos/i })).toHaveAttribute("href", "#/conceitos");

    const primeiro = screen.getByRole("article", { name: "O que é um heap?" });
    await usuario.click(within(primeiro).getByRole("button", { name: "Ver resposta" }));

    expect(screen.getByText("Uma árvore.")).toBeInTheDocument();
    expect(screen.queryByText("O(log n).")).not.toBeInTheDocument();
  });

  it("cria um card, limpa o formulário e avisa que ele espera na aba Aprovar", async () => {
    const api = umaApi();
    const aoCriarCard = vi.fn();
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" aoCriarCard={aoCriarCard} />);
    const frente = await screen.findByRole("textbox", { name: "Pergunta" });

    await usuario.type(frente, "  Para que serve um heap?  ");
    await usuario.type(screen.getByRole("textbox", { name: "Resposta" }), "Fila de prioridade.");
    await usuario.click(screen.getByRole("button", { name: "Criar card" }));

    expect(await screen.findByRole("status")).toHaveTextContent(/esperando na aba Aprovar/i);
    expect(api.chamadas).toContain(
      'criarCard:c1:["Para que serve um heap?","Fila de prioridade."]',
    );
    expect(frente).toHaveValue("");
    expect(aoCriarCard).toHaveBeenCalledOnce();
  });

  it("não envia sem pergunta e resposta", async () => {
    const api = umaApi();
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" />);

    await usuario.type(await screen.findByRole("textbox", { name: "Pergunta" }), "Só a pergunta");
    await usuario.click(screen.getByRole("button", { name: "Criar card" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Preencha a pergunta e a resposta.");
    expect(api.chamadas).toEqual([]);
  });

  it("se o servidor recusar, mantém o que ele escreveu", async () => {
    const api = umaApi();
    api.falhaNaProximaAcao = "O servidor recusou.";
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" />);
    const frente = await screen.findByRole("textbox", { name: "Pergunta" });

    await usuario.type(frente, "Pergunta?");
    await usuario.type(screen.getByRole("textbox", { name: "Resposta" }), "Resposta.");
    await usuario.click(screen.getByRole("button", { name: "Criar card" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("O servidor recusou.");
    expect(frente).toHaveValue("Pergunta?");
  });

  it("conceito que não está entre os aprovados é avisado", async () => {
    render(<Conceitos api={umaApi()} conceitoId="sumido" />);

    expect(await screen.findByText("Não achei esse conceito.")).toBeInTheDocument();
  });

  it("se a lista não carregar, avisa e deixa tentar de novo", async () => {
    const api = umaApi();
    api.falhaAoListarConceitos = new ErroDaApi("sem rede");
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId={null} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("sem rede");

    api.falhaAoListarConceitos = null;
    await usuario.click(screen.getByRole("button", { name: "Tentar de novo" }));

    expect(await screen.findByRole("link", { name: "Heap" })).toBeInTheDocument();
  });
});

describe("página do conceito com múltipla escolha (ADR 0056)", () => {
  it("mostra as alternativas e só diz qual é a certa depois de pedir a resposta", async () => {
    const api = umaApi();
    api.cardsDoConceito = cards({
      cards: [
        {
          id: "m1",
          frente: "Qual estrutura tem a propriedade de heap?",
          verso: "A árvore binária completa.",
          situacao: "ativo",
          tipo: "multipla_escolha",
          detalhes: { alternativas: ["Árvore binária", "Fila", "Pilha"], correta: 0 },
        },
      ],
    });
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" />);

    const card = await screen.findByRole("article", {
      name: "Qual estrutura tem a propriedade de heap?",
    });
    expect(within(card).getByText("Fila")).toBeInTheDocument();
    expect(within(card).queryByText("(certa)")).not.toBeInTheDocument();
    expect(within(card).queryByText("A árvore binária completa.")).not.toBeInTheDocument();

    await usuario.click(within(card).getByRole("button", { name: "Ver resposta" }));

    expect(within(card).getByText("(certa)")).toBeInTheDocument();
    expect(within(card).getByText("A árvore binária completa.")).toBeInTheDocument();
  });
});

describe("foco (ADR 0059)", () => {
  it("põe e tira uma área do foco", async () => {
    const api = umaApi();
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId={null} />);

    await usuario.click(await screen.findByRole("button", { name: "Foco em Árvores" }));
    await usuario.click(await screen.findByRole("button", { name: "Tirar do foco: Árvores" }));

    expect(api.acoes).toEqual(["mudarFoco:Árvores:true", "mudarFoco:Árvores:false"]);
  });

  it("conceito sem área não tem botão de foco", async () => {
    render(<Conceitos api={umaApi()} conceitoId={null} />);
    await screen.findByRole("button", { name: "Foco em Árvores" });

    expect(screen.queryByRole("button", { name: "Foco em Sem área" })).not.toBeInTheDocument();
  });

  it("uma área que já não existe ainda pode sair do foco", async () => {
    const api = umaApi();
    api.foco = ["Área antiga"];
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId={null} />);

    await usuario.click(await screen.findByRole("button", { name: "Tirar do foco: Área antiga" }));

    expect(api.acoes).toEqual(["mudarFoco:Área antiga:false"]);
  });
});

describe("assunto na página do conceito (ADR 0060)", () => {
  const ativo = {
    id: "k1",
    frente: "Pergunta?",
    verso: "Resposta.",
    situacao: "ativo" as const,
    tipo: "pergunta_resposta" as const,
  };

  it("tira o assunto depois de confirmar", async () => {
    const api = umaApi();
    api.cardsDoConceito = cards({ cards: [ativo] });
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" />);

    await usuario.click(await screen.findByRole("button", { name: "Não quero este assunto" }));
    expect(api.acoes).toEqual([]);
    await usuario.click(screen.getByRole("button", { name: "Sim, tirar o assunto" }));

    expect(api.acoes).toEqual(["suspenderConceito:c1"]);
  });

  it("traz de volta o que está suspenso", async () => {
    const api = umaApi();
    api.cardsDoConceito = cards({ suspensos: 2 });
    const usuario = userEvent.setup();
    render(<Conceitos api={api} conceitoId="c1" />);

    await usuario.click(
      await screen.findByRole("button", { name: "Trazer de volta os suspensos (2)" }),
    );

    expect(api.acoes).toEqual(["reativarConceito:c1"]);
  });
});

describe("pré-requisitos na página do conceito", () => {
  const arvore = { id: "c2", nome: "Índice composto", area: null, situacao: "aprovado" } as const;

  it("liga um conceito aprovado, sem oferecer ele mesmo", async () => {
    const usuario = userEvent.setup();
    const api = umaApi();
    render(<Conceitos api={api} conceitoId="c1" />);

    await usuario.click(await screen.findByRole("button", { name: "+ Pré-requisito" }));
    expect(screen.queryByRole("button", { name: /^Heap/ })).not.toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /^Índice composto/ }));

    expect(api.acoes).toContain("ligarPrerequisito:c1:c2");
  });

  it("mostra o nível de evidência de cada ligação", async () => {
    const api = umaApi();
    api.prerequisitos = { precisa_de: [arvore], base_para: [], tirados: [] };
    api.evidencia = [{ conceito_id: "c2", nivel: "nao_testado", respostas: 0, dias: 0 }];
    render(<Conceitos api={api} conceitoId="c1" />);

    expect(await screen.findByText("não testado")).toBeInTheDocument();
  });

  it("tira uma ligação e devolve a que foi tirada", async () => {
    const usuario = userEvent.setup();
    const api = umaApi();
    api.prerequisitos = {
      precisa_de: [arvore],
      base_para: [],
      tirados: [{ ...arvore, id: "c3", nome: "Sem lugar" }],
    };
    render(<Conceitos api={api} conceitoId="c1" />);

    await usuario.click(
      await screen.findByRole("button", { name: "Tirar pré-requisito: Índice composto" }),
    );
    await usuario.click(screen.getByRole("button", { name: "Devolver pré-requisito: Sem lugar" }));

    expect(api.acoes).toEqual(["tirarPrerequisito:c1:c2", "ligarPrerequisito:c1:c3"]);
  });
});
