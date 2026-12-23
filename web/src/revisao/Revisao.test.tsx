import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ErroDaApi,
  type ApiDeRevisao,
  type CardParaRevisar,
  type Confianca,
  type Nota,
  type Resposta,
  type Sessao,
} from "../api/cliente";
import { Revisao } from "./Revisao";

function umCard(frente: string, eNovo = false): CardParaRevisar {
  return {
    card_id: `id-${frente}`,
    conceito_id: "conceito",
    conceito: "Heap",
    frente,
    verso: `verso de ${frente}`,
    e_novo: eNovo,
    tipo: "pergunta_resposta",
    // 1 min, 10 min, 3 dias, 8 dias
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

/** Fake da API: devolve as sessões preparadas, em ordem, e anota as respostas. */
class ApiFalsa implements ApiDeRevisao {
  readonly respostas: { cardId: string; nota: Nota; confianca?: Confianca }[] = [];
  buscas = 0;
  private readonly sessoes: (Sessao | ErroDaApi)[];
  falhasAoResponder: string[] = [];
  readonly suspensos: string[] = [];
  readonly desfeitas: string[] = [];
  falhaAoDesfazer: string | null = null;

  constructor(...sessoes: (Sessao | ErroDaApi)[]) {
    this.sessoes = sessoes;
  }

  /** O `continuar` de cada busca, em ordem. */
  readonly pedidos: boolean[] = [];

  buscarSessao(continuar = false): Promise<Sessao> {
    this.pedidos.push(continuar);
    this.buscas += 1;
    const proxima = this.sessoes.length > 1 ? this.sessoes.shift() : this.sessoes[0];
    if (proxima === undefined) return Promise.reject(new ErroDaApi("nenhuma sessão preparada"));
    if (proxima instanceof ErroDaApi) return Promise.reject(proxima);
    return Promise.resolve(proxima);
  }

  suspenderCard(cardId: string): Promise<void> {
    const falha = this.falhasAoResponder.shift();
    if (falha !== undefined) return Promise.reject(new ErroDaApi(falha));
    this.suspensos.push(cardId);
    return Promise.resolve();
  }

  readonly doAquecimento: string[] = [];

  responder(
    cardId: string,
    nota: Nota,
    confianca?: Confianca,
    aquecimento?: boolean,
  ): Promise<Resposta> {
    const falha = this.falhasAoResponder.shift();
    if (falha !== undefined) return Promise.reject(new ErroDaApi(falha));
    this.respostas.push({ cardId, nota, confianca });
    if (aquecimento === true) this.doAquecimento.push(cardId);
    return Promise.resolve({
      revisao_id: `revisao-${String(this.respostas.length)}`,
      vence_em: "2026-12-05T12:00:00-03:00",
    });
  }

  readonly assuntosTirados: string[] = [];

  suspenderConceito(conceitoId: string): Promise<void> {
    const falha = this.falhasAoResponder.shift();
    if (falha !== undefined) return Promise.reject(new ErroDaApi(falha));
    this.assuntosTirados.push(conceitoId);
    return Promise.resolve();
  }

  desfazerResposta(revisaoId: string): Promise<void> {
    if (this.falhaAoDesfazer !== null) return Promise.reject(new ErroDaApi(this.falhaAoDesfazer));
    this.desfeitas.push(revisaoId);
    return Promise.resolve();
  }
}

afterEach(() => {
  vi.useRealTimers();
});

describe("Revisao", () => {
  it("mostra a frente, revela o verso e grava a nota antes de passar ao próximo", async () => {
    const api = new ApiFalsa(
      umaSessao({ vencidos: [umCard("O que é um heap?"), umCard("B-tree")] }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    expect(await screen.findByText("O que é um heap?")).toBeInTheDocument();
    expect(screen.queryByText("verso de O que é um heap?")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /bom/i })).not.toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    expect(screen.getByText("verso de O que é um heap?")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    expect(await screen.findByText("B-tree")).toBeInTheDocument();
    expect(api.respostas).toEqual([{ cardId: "id-O que é um heap?", nota: "bom" }]);
    expect(screen.getByText("1 feito · 1 na fila")).toBeInTheDocument();
  });

  it("diz de que conceito é o card", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("O que é um heap?")] }));
    render(<Revisao api={api} />);

    expect(await screen.findByText("Heap")).toBeInTheDocument();
  });

  it("funciona pelo teclado: espaço revela e 1 a 4 dão a nota", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b"), umCard("c")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.keyboard("3"); // antes de revelar, nota não vale
    expect(api.respostas).toEqual([]);

    await usuario.keyboard(" ");
    await usuario.keyboard("1");
    await screen.findByText("b");
    await usuario.keyboard("{Enter}");
    await usuario.keyboard("4");
    await screen.findByText("c");

    expect(api.respostas).toEqual([
      { cardId: "id-a", nota: "errei" },
      { cardId: "id-b", nota: "facil" },
    ]);
  });

  it("marcar não revela: dá para trocar antes de mostrar a resposta (ADR 0037)", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.click(screen.getByRole("button", { name: /certeza/i }));
    expect(screen.queryByText("verso de a")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /certeza/i })).toHaveAttribute(
      "aria-pressed",
      "true",
    );

    await usuario.click(screen.getByRole("button", { name: /talvez/i }));
    expect(screen.getByRole("button", { name: /certeza/i })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    expect(screen.getByText("Você marcou: Talvez")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /errei/i }));

    await screen.findByText("b");
    expect(api.respostas).toEqual([{ cardId: "id-a", nota: "errei", confianca: "talvez" }]);
    // A marca vale só para o card em que foi feita.
    expect(screen.queryByText(/você marcou/i)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /talvez/i })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });

  it("tocar de novo no grau marcado desmarca", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.click(screen.getByRole("button", { name: /seguro/i }));
    await usuario.click(screen.getByRole("button", { name: /seguro/i }));
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));

    expect(screen.queryByText(/você marcou/i)).not.toBeInTheDocument();
  });

  it("clicar num grau e apertar espaço mostra a resposta sem desmarcar", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.click(screen.getByRole("button", { name: /seguro/i }));
    await usuario.keyboard("r"); // com o foco no botão, a letra ainda troca a marca
    await usuario.click(screen.getByRole("button", { name: /certeza/i }));
    await usuario.click(screen.getByRole("button", { name: /seguro/i }));
    await usuario.keyboard(" ");

    expect(screen.getByText("verso de a")).toBeInTheDocument();
    expect(screen.getByText("Você marcou: Seguro")).toBeInTheDocument();
  });

  it("pular a confiança é permitido: a resposta vai sem ela", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    await waitFor(() => {
      expect(api.respostas).toHaveLength(1);
    });
    expect(api.respostas[0]?.confianca).toBeUndefined();
  });

  it("as teclas Q, W, E e R marcam a confiança; espaço revela e a nota vale", async () => {
    const api = new ApiFalsa(
      umaSessao({ vencidos: [umCard("a"), umCard("b"), umCard("c"), umCard("d")] }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    for (const [tecla, proximo] of [
      ["q", "b"],
      ["W", "c"],
      ["e", "d"],
    ] as const) {
      await usuario.keyboard(tecla);
      await usuario.keyboard(" ");
      await usuario.keyboard("3");
      await screen.findByText(proximo);
    }
    await usuario.keyboard("r");
    await usuario.keyboard(" ");
    await usuario.keyboard("3");
    await waitFor(() => {
      expect(api.respostas).toHaveLength(4);
    });

    expect(api.respostas.map((r) => r.confianca)).toEqual([
      "chutando",
      "talvez",
      "seguro",
      "certeza",
    ]);
  });

  it("depois de revelar, as teclas de confiança não fazem nada", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.keyboard(" ");
    await usuario.keyboard("r");

    expect(screen.queryByText(/você marcou/i)).not.toBeInTheDocument();
    expect(api.respostas).toEqual([]);
  });

  it("marca os cards novos", async () => {
    render(<Revisao api={new ApiFalsa(umaSessao({ novos: [umCard("novo card", true)] }))} />);

    expect(await screen.findByText("novo")).toBeInTheDocument();
  });

  it("quando a fila acaba e nada mais vence hoje, encerra o dia", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("único")] }), umaSessao());
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("único");

    await usuario.keyboard(" ");
    await usuario.keyboard("3");

    expect(await screen.findByRole("heading", { name: "Terminou por hoje" })).toBeInTheDocument();
    expect(screen.getByText("Você revisou 1 card nesta sessão.")).toBeInTheDocument();
    expect(api.buscas).toBe(2);
  });

  it("sem nada para revisar, diz isso", async () => {
    render(<Revisao api={new ApiFalsa(umaSessao())} />);

    expect(await screen.findByText("Nenhum card para revisar agora.")).toBeInTheDocument();
  });

  it("o card errado volta na mesma sessão: espera e busca de novo na hora", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date("2026-12-02T15:04:00Z")); // 12:04 em São Paulo
    const api = new ApiFalsa(
      umaSessao({ aguardando: 1, proximo_vencimento: "2026-12-02T12:10:00-03:00" }),
      umaSessao({ vencidos: [umCard("voltou")] }),
    );
    render(<Revisao api={api} />);

    expect(
      await screen.findByText("Falta 1 card, que volta às 12:10 (daqui a 6 min)."),
    ).toBeInTheDocument();
    expect(api.buscas).toBe(1);

    await act(() => vi.advanceTimersByTimeAsync(6 * 60_000 + 1_000));

    expect(await screen.findByText("voltou")).toBeInTheDocument();
    expect(api.buscas).toBe(2);
  });

  it("enquanto espera, dá para verificar na hora", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date("2026-12-02T15:04:00Z"));
    const api = new ApiFalsa(
      umaSessao({ aguardando: 2, proximo_vencimento: "2026-12-02T12:10:00-03:00" }),
      umaSessao({ vencidos: [umCard("voltou")] }),
    );
    const usuario = userEvent.setup({ advanceTimers: (ms) => vi.advanceTimersByTime(ms) });
    render(<Revisao api={api} />);

    expect(await screen.findByText(/Faltam 2 cards/)).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Verificar agora" }));

    expect(await screen.findByText("voltou")).toBeInTheDocument();
    expect(api.buscas).toBe(2);
  });

  it("a contagem regressiva anda sozinha", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date("2026-12-02T15:04:00Z"));
    const api = new ApiFalsa(
      umaSessao({ aguardando: 1, proximo_vencimento: "2026-12-02T12:10:00-03:00" }),
    );
    render(<Revisao api={api} />);
    expect(await screen.findByText(/daqui a 6 min/)).toBeInTheDocument();

    await act(() => vi.advanceTimersByTimeAsync(3 * 60_000));

    expect(screen.getByText(/daqui a 3 min/)).toBeInTheDocument();
    expect(api.buscas).toBe(1);
  });

  it("mesmo com o próximo card longe, pergunta de novo dentro de uma hora", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.setSystemTime(new Date("2026-12-02T15:04:00Z"));
    const api = new ApiFalsa(
      umaSessao({ aguardando: 1, proximo_vencimento: "2026-12-02T23:00:00-03:00" }),
      umaSessao(),
    );
    render(<Revisao api={api} />);
    await screen.findByText(/Falta 1 card/);

    await act(() => vi.advanceTimersByTimeAsync(60 * 60_000));

    expect(await screen.findByRole("heading", { name: "Terminou por hoje" })).toBeInTheDocument();
    expect(api.buscas).toBe(2);
  });

  it("se gravar a nota falhar, avisa e o card continua na tela", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    api.falhasAoResponder.push("Card não encontrado.");
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.keyboard(" ");
    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Card não encontrado.");
    expect(screen.getByText("a")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    expect(await screen.findByText("b")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(api.respostas).toEqual([{ cardId: "id-a", nota: "bom" }]);
  });

  it("uma nota repetida antes da primeira ser gravada não conta duas vezes", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    render(<Revisao api={api} />);
    await screen.findByText("a");

    fireEvent.keyDown(window, { key: " " });
    fireEvent.keyDown(window, { key: "3" });
    fireEvent.keyDown(window, { key: "3" }); // antes de o servidor responder à primeira

    expect(await screen.findByText("b")).toBeInTheDocument();
    expect(api.respostas).toEqual([{ cardId: "id-a", nota: "bom" }]);
  });

  it("se a sessão não carregar, avisa e deixa tentar de novo", async () => {
    const api = new ApiFalsa(
      new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?"),
      umaSessao({ vencidos: [umCard("a")] }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Ele está ligado?");

    await usuario.click(screen.getByRole("button", { name: "Tentar de novo" }));

    expect(await screen.findByText("a")).toBeInTheDocument();
  });
});

describe("Está errado", () => {
  async function revelar(api: ApiFalsa) {
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await usuario.click(await screen.findByRole("button", { name: /mostrar resposta/i }));
    return usuario;
  }

  it("só aparece depois de ver a resposta e pede confirmação", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    expect(screen.queryByRole("button", { name: "Está errado" })).not.toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    await usuario.click(screen.getByRole("button", { name: "Está errado" }));
    await usuario.click(screen.getByRole("button", { name: "Cancelar" }));

    expect(api.suspensos).toEqual([]);
    expect(screen.getByRole("button", { name: "Está errado" })).toBeInTheDocument();
  });

  it("tira o card sem contar como feito e sem dar nota", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    const usuario = await revelar(api);

    await usuario.click(screen.getByRole("button", { name: "Está errado" }));
    await usuario.click(screen.getByRole("button", { name: "Sim, tirar" }));

    expect(await screen.findByText("b")).toBeInTheDocument();
    expect(api.suspensos).toEqual(["id-a"]);
    expect(api.respostas).toEqual([]);
    expect(screen.getByText("0 feitos · 1 na fila")).toBeInTheDocument();
  });

  it("se o servidor falhar, o card fica", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    api.falhasAoResponder = ["Sem servidor."];
    const usuario = await revelar(api);

    await usuario.click(screen.getByRole("button", { name: "Está errado" }));
    await usuario.click(screen.getByRole("button", { name: "Sim, tirar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Sem servidor.");
    expect(screen.getByText("verso de a")).toBeInTheDocument();
  });
});

describe("Não quero este assunto (ADR 0060)", () => {
  const deOutro = (frente: string) => ({ ...umCard(frente), conceito_id: "outro" });

  it("pede confirmação e tira todos os cards do assunto, sem contar como feito", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), deOutro("b"), umCard("c")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.click(screen.getByRole("button", { name: "Não quero este assunto" }));
    expect(api.assuntosTirados).toEqual([]);
    await usuario.click(screen.getByRole("button", { name: "Sim, tirar o assunto" }));

    expect(await screen.findByText("b")).toBeInTheDocument();
    expect(api.assuntosTirados).toEqual(["conceito"]);
    expect(screen.getByText("0 feitos · 1 na fila")).toBeInTheDocument();
  });

  it("se o servidor falhar, o card fica", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    api.falhasAoResponder = ["Sem servidor."];
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");

    await usuario.click(screen.getByRole("button", { name: "Não quero este assunto" }));
    await usuario.click(screen.getByRole("button", { name: "Sim, tirar o assunto" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Sem servidor.");
    expect(screen.getByText("a")).toBeInTheDocument();
  });
});

describe("Meta de cards novos (ADR 0048)", () => {
  const cumprida = umaSessao({ novos_hoje: 10, ha_mais_novos: true });

  it("cumprida a meta, continua com um card novo por vez até ele parar", async () => {
    const api = new ApiFalsa(
      cumprida,
      umaSessao({ novos: [umCard("onze", true)], novos_hoje: 10, ha_mais_novos: true }),
      umaSessao({ novos: [umCard("doze", true)], novos_hoje: 11, ha_mais_novos: true }),
      umaSessao({ novos_hoje: 11, ha_mais_novos: true }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    expect(await screen.findByText("Cards novos hoje: 10 (meta: 10).")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /continuar com cards novos/i }));

    await screen.findByText("onze");
    expect(screen.getByText("Cards novos hoje: 10 (meta: 10).")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    await screen.findByText("doze");
    await usuario.click(screen.getByRole("button", { name: /parar de ver novos/i }));

    await screen.findByText("Cards novos hoje: 11 (meta: 10).");
    expect(screen.queryByText("doze")).not.toBeInTheDocument();
    expect(api.pedidos).toEqual([false, true, true, false]);
    expect(api.respostas).toHaveLength(1);
  });

  it("enquanto espera um card errado, também dá para continuar", async () => {
    const api = new ApiFalsa(
      umaSessao({
        aguardando: 1,
        proximo_vencimento: new Date(Date.now() + 600_000).toISOString(),
        novos_hoje: 10,
        ha_mais_novos: true,
      }),
      umaSessao({ novos: [umCard("onze", true)], novos_hoje: 10 }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    await usuario.click(await screen.findByRole("button", { name: /continuar com cards novos/i }));

    expect(await screen.findByText("onze")).toBeInTheDocument();
  });

  it("sem card novo sobrando, não oferece continuar", async () => {
    render(<Revisao api={new ApiFalsa(umaSessao({ novos_hoje: 3 }))} />);

    await screen.findByText("Terminou por hoje");
    expect(screen.queryByRole("button", { name: /continuar/i })).not.toBeInTheDocument();
  });
});

describe("prévia do intervalo e desfazer (ADR 0032)", () => {
  it("cada botão de nota mostra em quanto tempo o card volta", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));

    expect(screen.getByRole("button", { name: /errei/i })).toHaveTextContent("1 min");
    expect(screen.getByRole("button", { name: /difícil/i })).toHaveTextContent("10 min");
    expect(screen.getByRole("button", { name: /bom/i })).toHaveTextContent("3 d");
    expect(screen.getByRole("button", { name: /fácil/i })).toHaveTextContent("8 d");
  });

  it("depois de responder, avisa e deixa desfazer: o card volta ao começo, sem revelar", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    expect(screen.queryByRole("button", { name: /desfazer/i })).not.toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    await usuario.click(screen.getByRole("button", { name: /bom/i }));
    await screen.findByText("b");

    expect(screen.getByText(/você respondeu/i)).toHaveTextContent("Bom. O card volta em 3 d.");
    await usuario.click(screen.getByRole("button", { name: /desfazer/i }));

    await waitFor(() => {
      expect(screen.getByText("a")).toBeInTheDocument();
    });
    expect(api.desfeitas).toEqual(["revisao-1"]);
    expect(screen.queryByText("verso de a")).not.toBeInTheDocument();
    expect(screen.getByText("0 feitos · 2 na fila")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /desfazer/i })).not.toBeInTheDocument();
  });

  it("só a última resposta: responder de novo troca o que o botão desfaz", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b"), umCard("c")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    await usuario.keyboard(" 3");
    await screen.findByText("b");
    await usuario.keyboard(" 4");
    await screen.findByText("c");

    expect(screen.getByText(/você respondeu/i)).toHaveTextContent("Fácil. O card volta em 8 d.");
    await usuario.click(screen.getByRole("button", { name: /desfazer/i }));

    await waitFor(() => {
      expect(screen.getByText("b")).toBeInTheDocument();
    });
    expect(api.desfeitas).toEqual(["revisao-2"]);
  });

  it("depois da última resposta do dia ainda dá para desfazer, e o card volta", async () => {
    const api = new ApiFalsa(
      umaSessao({ vencidos: [umCard("a")] }),
      umaSessao(), // terminou
      umaSessao({ vencidos: [umCard("a")] }), // depois de desfeito, a sessão o traz de volta
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    await usuario.keyboard(" 3");
    await screen.findByText("Terminou por hoje");

    await usuario.click(screen.getByRole("button", { name: /desfazer/i }));

    expect(await screen.findByText("a")).toBeInTheDocument();
    expect(screen.getByText("0 feitos · 1 na fila")).toBeInTheDocument();
    expect(screen.queryByText("Terminou por hoje")).not.toBeInTheDocument();
  });

  it("o card desfeito passa à frente mesmo que a sessão o traga depois dos outros", async () => {
    const api = new ApiFalsa(
      umaSessao({ vencidos: [umCard("a")] }),
      umaSessao(), // terminou
      umaSessao({ vencidos: [umCard("outro"), umCard("a")] }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    await usuario.keyboard(" 3");
    await screen.findByText("Terminou por hoje");

    await usuario.click(screen.getByRole("button", { name: /desfazer/i }));

    expect(await screen.findByText("a")).toBeInTheDocument();
    expect(screen.queryByText("outro")).not.toBeInTheDocument();
    expect(screen.getByText("0 feitos · 2 na fila")).toBeInTheDocument();
  });

  it("a tecla Z desfaz", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    await usuario.keyboard(" 3");
    await screen.findByText("b");

    await usuario.keyboard("z");

    await waitFor(() => {
      expect(api.desfeitas).toEqual(["revisao-1"]);
    });
    expect(await screen.findByText("a")).toBeInTheDocument();
  });

  it("se o servidor recusar, mostra o motivo e o aviso some", async () => {
    const api = new ApiFalsa(umaSessao({ vencidos: [umCard("a"), umCard("b")] }));
    api.falhaAoDesfazer = "Só a última resposta pode ser desfeita.";
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("a");
    await usuario.keyboard(" 3");
    await screen.findByText("b");

    await usuario.click(screen.getByRole("button", { name: /desfazer/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Não deu para desfazer: Só a última resposta pode ser desfeita.",
    );
    expect(screen.queryByRole("button", { name: /desfazer/i })).not.toBeInTheDocument();
    expect(screen.getByText("b")).toBeInTheDocument();
  });
});

function umaMultipla(frente: string): CardParaRevisar {
  return {
    ...umCard(frente),
    tipo: "multipla_escolha",
    detalhes: { alternativas: ["Árvore binária", "Fila", "Pilha", "Grafo"], correta: 0 },
  };
}

function umTermo(frente: string): CardParaRevisar {
  return {
    ...umCard(frente),
    tipo: "termo",
    detalhes: { como_funciona: "Uma chave evita aplicar duas vezes.", onde_aparece: "Pagamentos." },
  };
}

describe("Revisao de múltipla escolha e de termo (ADR 0056)", () => {
  it("mostra as alternativas, e tocar numa delas revela a resposta e marca a certa", async () => {
    const api = new ApiFalsa(umaSessao({ novos: [umaMultipla("Qual é o heap?")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    await screen.findByText("Qual é o heap?");
    const alternativas = within(screen.getByRole("list", { name: "Alternativas" }));
    expect(alternativas.getAllByRole("button")).toHaveLength(4);
    expect(screen.queryByText("verso de Qual é o heap?")).not.toBeInTheDocument();

    await usuario.click(alternativas.getByRole("button", { name: /Árvore binária/ }));

    expect(screen.getByText("verso de Qual é o heap?")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Você acertou.");
    expect(alternativas.getByRole("button", { name: /Árvore binária.*certa/ })).toBeDisabled();
    expect(screen.queryByText("sugerido")).not.toBeInTheDocument();
  });

  it("errar uma alternativa sugere Errei, mas quem escolhe a nota é ele", async () => {
    const api = new ApiFalsa(umaSessao({ novos: [umaMultipla("Qual é o heap?")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("Qual é o heap?");

    await usuario.click(screen.getByRole("button", { name: /Fila/ }));

    expect(screen.getByRole("status")).toHaveTextContent("Você errou.");
    expect(screen.getByRole("button", { name: /Fila.*a sua/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Árvore binária.*certa/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Errei.*sugerido/ })).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /Difícil/ }));
    expect(api.respostas).toEqual([
      { cardId: "id-Qual é o heap?", nota: "dificil", confianca: undefined },
    ]);
  });

  it("pedir a resposta sem escolher também sugere Errei", async () => {
    const api = new ApiFalsa(umaSessao({ novos: [umaMultipla("Qual é o heap?")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("Qual é o heap?");

    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));

    expect(screen.getByRole("status")).toHaveTextContent("Você não escolheu uma alternativa.");
    expect(screen.getByRole("button", { name: /Errei.*sugerido/ })).toBeInTheDocument();
  });

  it("termo pede para explicar e revela as três camadas de uma vez", async () => {
    const api = new ApiFalsa(umaSessao({ novos: [umTermo("Idempotência")] }));
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    expect(await screen.findByText("Explique com as suas palavras:")).toBeInTheDocument();
    expect(screen.queryByText("Como funciona")).not.toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));

    expect(screen.getByText("verso de Idempotência")).toBeInTheDocument();
    expect(screen.getByText("Uma chave evita aplicar duas vezes.")).toBeInTheDocument();
    expect(screen.getByText("Pagamentos.")).toBeInTheDocument();
    expect(screen.queryByText("sugerido")).not.toBeInTheDocument();
  });
});

describe("aquecimento (ADR 0062)", () => {
  const sessao = () => umaSessao({ aquecimento: [umCard("base")], vencidos: [umCard("assunto")] });

  afterEach(() => {
    localStorage.clear();
  });

  it("vem antes da fila e a resposta vai marcada", async () => {
    const api = new ApiFalsa(sessao());
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);

    expect(await screen.findByText("base")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Pular aquecimento" })).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    expect(await screen.findByText("assunto")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Pular aquecimento" })).not.toBeInTheDocument();
    expect(api.doAquecimento).toEqual(["id-base"]);
  });

  it("pulado, não volta no mesmo dia", async () => {
    const api = new ApiFalsa(sessao());
    const usuario = userEvent.setup();
    const { unmount } = render(<Revisao api={api} />);

    await usuario.click(await screen.findByRole("button", { name: "Pular aquecimento" }));
    expect(screen.getByText("assunto")).toBeInTheDocument();
    expect(api.respostas).toEqual([]);

    unmount();
    render(<Revisao api={api} />);
    expect(await screen.findByText("assunto")).toBeInTheDocument();
    expect(screen.queryByText("base")).not.toBeInTheDocument();
  });

  it("avisa do pré-requisito e tira o aviso quando ele é acertado", async () => {
    const aviso = { conceito_id: "base", nome: "Árvore", motivo: "errou" as const };
    const api = new ApiFalsa(
      umaSessao({
        vencidos: [
          { ...umCard("da base"), conceito_id: "base" },
          { ...umCard("assunto"), atencao: [aviso] },
        ],
      }),
    );
    const usuario = userEvent.setup();
    render(<Revisao api={api} />);
    await screen.findByText("da base");
    await usuario.click(screen.getByRole("button", { name: /mostrar resposta/i }));
    await usuario.click(screen.getByRole("button", { name: /bom/i }));

    expect(await screen.findByText("assunto")).toBeInTheDocument();
    expect(screen.queryByText(/Antes deste assunto/)).not.toBeInTheDocument();
  });

  it("mostra o aviso com o nome", async () => {
    const atencao = [{ conceito_id: "x", nome: "Árvore", motivo: "nao_testado" as const }];
    const api = new ApiFalsa(umaSessao({ novos: [{ ...umCard("assunto"), atencao }] }));
    render(<Revisao api={api} />);

    const aviso = await screen.findByText(/Antes deste assunto/);
    expect(aviso).toHaveTextContent("Árvore (ainda não testado)");
  });
});
