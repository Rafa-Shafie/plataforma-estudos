// @vitest-environment node
import { describe, expect, it } from "vitest";

import { criarApi, ErroDaApi } from "./cliente";

/** Um fetch falso que anota os pedidos e responde o que o teste mandar. */
function servidor(resposta: () => Response) {
  const pedidos: { metodo: string; caminho: string; corpo: string }[] = [];
  const buscar = async (entrada: RequestInfo | URL, opcoes?: RequestInit) => {
    const pedido = new Request(entrada, opcoes);
    pedidos.push({
      metodo: pedido.method,
      caminho: new URL(pedido.url).pathname,
      corpo: await pedido.text(),
    });
    return resposta();
  };
  return { pedidos, api: criarApi("http://servidor", buscar) };
}

const json = (status: number, corpo: unknown) =>
  new Response(JSON.stringify(corpo), {
    status,
    headers: { "Content-Type": "application/json" },
  });

describe("criarApi", () => {
  it("lê a sessão do dia", async () => {
    const { api, pedidos } = servidor(() =>
      json(200, {
        dia_de_estudo: "2026-12-02",
        vencidos: [],
        novos: [],
        aguardando: 0,
        proximo_vencimento: null,
      }),
    );

    expect((await api.buscarSessao()).dia_de_estudo).toBe("2026-12-02");
    expect(pedidos).toEqual([{ metodo: "GET", caminho: "/api/sessao", corpo: "" }]);
  });

  it("pede para continuar com cards novos (ADR 0048)", async () => {
    const enderecos: string[] = [];
    const api = criarApi("http://servidor", (entrada, opcoes) => {
      enderecos.push(new Request(entrada, opcoes).url);
      return Promise.resolve(json(200, {}));
    });

    await api.buscarSessao(true);

    expect(enderecos).toEqual(["http://servidor/api/sessao?continuar=true"]);
  });

  it("pede a sessão de um espaço (ADR 0064)", async () => {
    const enderecos: string[] = [];
    const api = criarApi("http://servidor", (entrada, opcoes) => {
      enderecos.push(new Request(entrada, opcoes).url);
      return Promise.resolve(json(200, {}));
    });

    await api.buscarSessao(false, "e1");

    expect(enderecos).toEqual(["http://servidor/api/sessao?espaco_id=e1"]);
  });

  it("move a área e muda a meta no endereço do espaço", async () => {
    const { api, pedidos } = servidor(() => new Response(null, { status: 204 }));

    await api.moverArea("Inglês", "e1");
    await api.mudarMetaDoEspaco("e1", 0);

    expect(pedidos).toEqual([
      { metodo: "PUT", caminho: "/api/espacos/e1/areas", corpo: '{"area":"Inglês"}' },
      { metodo: "PUT", caminho: "/api/espacos/e1/meta", corpo: '{"meta":0}' },
    ]);
  });

  it("edita um card com PUT e aceita a resposta 204 sem corpo", async () => {
    const { api, pedidos } = servidor(() => new Response(null, { status: 204 }));

    await api.editarCard("k1", "Frente?", "Verso.");

    expect(pedidos).toEqual([
      { metodo: "PUT", caminho: "/api/cards/k1", corpo: '{"frente":"Frente?","verso":"Verso."}' },
    ]);
  });

  it("aprovar tudo vai para a rota do conceito", async () => {
    const { api, pedidos } = servidor(() => json(200, { ids: [] }));

    await api.aprovarConceitoComCards("c1");

    expect(pedidos.map((p) => `${p.metodo} ${p.caminho}`)).toEqual([
      "POST /api/conceitos/c1/aprovar-com-cards",
    ]);
  });

  it("um erro de regra vira ErroDaApi com a mensagem do servidor", async () => {
    const { api } = servidor(() =>
      json(409, {
        erro: "transicao_de_card_invalida",
        mensagem: "Só um card proposto pode ser editado.",
      }),
    );

    await expect(api.editarCard("k1", "f", "v")).rejects.toEqual(
      new ErroDaApi("Só um card proposto pode ser editado.", 409),
    );
  });

  it("um erro sem corpo conhecido ainda diz o status", async () => {
    const { api } = servidor(() => new Response("falhou", { status: 500 }));

    await expect(api.descartarCard("k1")).rejects.toThrow("O servidor respondeu 500.");
  });

  it("sem rede, a mensagem diz para ver se o servidor está ligado", async () => {
    const api = criarApi("http://servidor", () => Promise.reject(new TypeError("fetch failed")));

    await expect(api.listarPropostas()).rejects.toThrow("Não consegui falar com o servidor.");
  });
});
