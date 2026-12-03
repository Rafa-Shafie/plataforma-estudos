// O cliente da API. Os tipos vêm de esquema.d.ts, gerado do OpenAPI do servidor (ADR 0024):
// se a API mudar e o front não acompanhar, o `tsc` reclama.
import createClient from "openapi-fetch";

import type { components, paths } from "./esquema";

export type Sessao = components["schemas"]["SessaoOut"];
export type CardParaRevisar = components["schemas"]["CardParaRevisarOut"];
export type Nota = components["schemas"]["Nota"];
export type Resposta = components["schemas"]["RespostaOut"];

/** Uma falha que dá para mostrar ao Rafael como está. */
export class ErroDaApi extends Error {
  readonly status: number | undefined;

  constructor(mensagem: string, status?: number) {
    super(mensagem);
    this.name = "ErroDaApi";
    this.status = status;
  }
}

/** O que a tela de revisão precisa do servidor. Os testes usam uma versão falsa. */
export interface ApiDeRevisao {
  buscarSessao(): Promise<Sessao>;
  responder(cardId: string, nota: Nota): Promise<Resposta>;
}

export function criarApi(baseUrl = ""): ApiDeRevisao {
  const cliente = createClient<paths>({ baseUrl });
  return {
    async buscarSessao() {
      const { data, error, response } = await semRede(() => cliente.GET("/api/sessao"));
      if (data === undefined) throw falhaDoServidor(error, response);
      return data;
    },
    async responder(cardId, nota) {
      const { data, error, response } = await semRede(() =>
        cliente.POST("/api/cards/{card_id}/resposta", {
          params: { path: { card_id: cardId } },
          body: { nota },
        }),
      );
      if (data === undefined) throw falhaDoServidor(error, response);
      return data;
    },
  };
}

/** O texto para mostrar de qualquer falha. */
export function mensagemDe(erro: unknown): string {
  if (erro instanceof ErroDaApi) return erro.message;
  return "Algo deu errado. Tente de novo.";
}

async function semRede<T>(chamada: () => Promise<T>): Promise<T> {
  try {
    return await chamada();
  } catch {
    throw new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?");
  }
}

function falhaDoServidor(corpo: unknown, resposta: Response): ErroDaApi {
  // Toda resposta de erro da API tem o formato ErroOut: {erro, mensagem} (ADR 0023).
  if (typeof corpo === "object" && corpo !== null && "mensagem" in corpo) {
    const { mensagem } = corpo;
    if (typeof mensagem === "string") return new ErroDaApi(mensagem, resposta.status);
  }
  return new ErroDaApi(`O servidor respondeu ${String(resposta.status)}.`, resposta.status);
}
