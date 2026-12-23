// A fila da sessão, como um reducer puro: fácil de testar sem tela e sem servidor.
// A regra (o que vence hoje, o limite de novos, a agenda) é do servidor; aqui só a ordem
// da tela (ADR 0024).
import type { CardParaRevisar, Confianca, Nota, Sessao } from "../api/cliente";

/** Os cards novos do dia contra a meta, e se sobra algum para continuar (ADR 0048). */
export interface Novos {
  hoje: number;
  meta: number;
  haMais: boolean;
}

/** Um card na fila; o que veio do aquecimento vai marcado (ADR 0062). */
export type CardNaFila = CardParaRevisar & { doAquecimento?: boolean };

export type Estado =
  | {
      fase: "carregando";
      feitos: number;
      /** Um card que acabou de ser desfeito: volta a ser o primeiro da fila (ADR 0032). */
      trazer?: CardNaFila;
    }
  | {
      fase: "revisando";
      fila: readonly CardNaFila[];
      revelado: boolean;
      /** A confiança marcada antes de revelar; nada se ele pulou (ADR 0037). */
      confianca: Confianca | null;
      novos: Novos;
      enviando: boolean;
      erro: string | null;
      feitos: number;
    }
  | { fase: "aguardando"; quantos: number; proximo: Date; novos: Novos; feitos: number }
  | { fase: "fim"; novos: Novos; feitos: number }
  | { fase: "falha"; mensagem: string; feitos: number };

export type Acao =
  | { tipo: "sessao-carregada"; sessao: Sessao }
  | { tipo: "falhou-ao-carregar"; mensagem: string }
  | { tipo: "marcar"; confianca: Confianca }
  | { tipo: "revelar" }
  | { tipo: "enviando" }
  | { tipo: "respondido"; nota: Nota }
  /** Larga o que falta do aquecimento, sem responder. */
  | { tipo: "pular-aquecimento" }
  | { tipo: "suspenso" }
  /** Saíram todos os cards do conceito (ADR 0060). */
  | { tipo: "assunto-retirado"; conceitoId: string }
  /** O Rafael desfez a última resposta: o card volta ao começo da fila, sem revelar. */
  | { tipo: "desfeito"; card: CardNaFila }
  | { tipo: "falhou-ao-responder"; mensagem: string }
  | { tipo: "recarregar" }
  /** Larga os cards novos da tela, sem responder, e busca a sessão de novo. */
  | { tipo: "parar" };

export const estadoInicial: Estado = { fase: "carregando", feitos: 0 };

export function reduzir(estado: Estado, acao: Acao): Estado {
  const { feitos } = estado;
  switch (acao.tipo) {
    case "sessao-carregada": {
      const { vencidos, novos: cardsNovos, aguardando, proximo_vencimento } = acao.sessao;
      const trazer = estado.fase === "carregando" ? estado.trazer : undefined;
      const aquecimento = acao.sessao.aquecimento.map((c) => ({ ...c, doAquecimento: true }));
      const fila = comOPrimeiro([...aquecimento, ...vencidos, ...cardsNovos], trazer?.card_id);
      const { novos_hoje, meta_de_novos, ha_mais_novos } = acao.sessao;
      const novos = { hoje: novos_hoje, meta: meta_de_novos, haMais: ha_mais_novos };
      if (fila.length > 0) {
        return {
          fase: "revisando",
          fila,
          revelado: false,
          confianca: null,
          novos,
          enviando: false,
          erro: null,
          feitos,
        };
      }
      if (aguardando > 0 && proximo_vencimento !== null) {
        return {
          fase: "aguardando",
          quantos: aguardando,
          proximo: new Date(proximo_vencimento),
          novos,
          feitos,
        };
      }
      return { fase: "fim", novos, feitos };
    }
    case "falhou-ao-carregar":
      return { fase: "falha", mensagem: acao.mensagem, feitos };
    case "marcar":
      // Só antes de revelar; marcar de novo o mesmo grau desmarca.
      if (estado.fase !== "revisando" || estado.revelado) return estado;
      return { ...estado, confianca: estado.confianca === acao.confianca ? null : acao.confianca };
    case "revelar":
      if (estado.fase !== "revisando" || estado.revelado) return estado;
      return { ...estado, revelado: true };
    case "enviando":
      if (estado.fase !== "revisando" || !estado.revelado || estado.enviando) return estado;
      return { ...estado, enviando: true, erro: null };
    case "respondido": {
      if (estado.fase !== "revisando" || !estado.enviando) return estado;
      const [respondido] = estado.fila;
      const fila = comOsAvisos(estado.fila.slice(1), respondido?.conceito_id, acao.nota);
      // Fila vazia: pergunta de novo ao servidor, que sabe se algum errado já voltou.
      if (fila.length === 0) return { fase: "carregando", feitos: feitos + 1 };
      return {
        ...estado,
        fila,
        revelado: false,
        confianca: null,
        enviando: false,
        erro: null,
        feitos: feitos + 1,
      };
    }
    case "pular-aquecimento": {
      if (estado.fase !== "revisando" || estado.enviando) return estado;
      const fila = estado.fila.filter((c) => c.doAquecimento !== true);
      if (fila.length === 0) return { fase: "carregando", feitos };
      return { ...estado, fila, revelado: false, confianca: null, erro: null };
    }
    case "suspenso": {
      // Sai da fila sem contar como feito: não houve resposta.
      if (estado.fase !== "revisando" || !estado.enviando) return estado;
      const fila = estado.fila.slice(1);
      if (fila.length === 0) return { fase: "carregando", feitos };
      return { ...estado, fila, revelado: false, confianca: null, enviando: false, erro: null };
    }
    case "assunto-retirado": {
      if (estado.fase !== "revisando") return estado;
      const fila = estado.fila.filter((c) => c.conceito_id !== acao.conceitoId);
      if (fila.length === 0) return { fase: "carregando", feitos };
      return { ...estado, fila, revelado: false, confianca: null, enviando: false, erro: null };
    }
    case "desfeito": {
      if (estado.fase !== "revisando") {
        return { fase: "carregando", feitos: Math.max(0, feitos - 1), trazer: acao.card };
      }
      if (estado.enviando) return estado;
      const novosHoje = acao.card.e_novo ? Math.max(0, estado.novos.hoje - 1) : estado.novos.hoje;
      return {
        ...estado,
        fila: [acao.card, ...estado.fila.filter((c) => c.card_id !== acao.card.card_id)],
        revelado: false,
        confianca: null,
        erro: null,
        novos: { ...estado.novos, hoje: novosHoje },
        feitos: Math.max(0, feitos - 1),
      };
    }
    case "falhou-ao-responder":
      if (estado.fase !== "revisando") return estado;
      return { ...estado, enviando: false, erro: acao.mensagem };
    case "recarregar":
      if (estado.fase === "revisando" || estado.fase === "carregando") return estado;
      return { fase: "carregando", feitos };
    case "parar":
      if (estado.fase !== "revisando" || estado.enviando) return estado;
      return { fase: "carregando", feitos };
  }
}

/**
 * A última resposta do conceito mudou: o aviso de quem depende dele acompanha, para não dizer
 * "errou" de algo que acabou de acertar.
 */
function comOsAvisos(fila: CardNaFila[], conceitoId: string | undefined, nota: Nota): CardNaFila[] {
  return fila.map((card) => {
    if (!card.atencao?.some((a) => a.conceito_id === conceitoId)) return card;
    const atencao = card.atencao.flatMap((a) => {
      if (a.conceito_id !== conceitoId) return [a];
      return nota === "errei" ? [{ ...a, motivo: "errou" as const }] : [];
    });
    return { ...card, atencao };
  });
}

/** Põe o card pedido na frente, se ele veio na sessão. */
function comOPrimeiro(fila: CardNaFila[], cardId: string | undefined): CardNaFila[] {
  const pedido = fila.find((card) => card.card_id === cardId);
  if (pedido === undefined) return fila;
  return [pedido, ...fila.filter((card) => card !== pedido)];
}

const HORA = new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" });

/** "Falta 1 card, que volta às 12:10 (daqui a 6 min)." */
export function descreverEspera(quantos: number, proximo: Date, agora: Date): string {
  const minutos = Math.max(1, Math.ceil((proximo.getTime() - agora.getTime()) / 60_000));
  const daqui = minutos < 60 ? `${String(minutos)} min` : formatarHoras(minutos);
  const quando = `às ${HORA.format(proximo)} (daqui a ${daqui})`;
  if (quantos === 1) return `Falta 1 card, que volta ${quando}.`;
  return `Faltam ${String(quantos)} cards. O próximo volta ${quando}.`;
}

function formatarHoras(minutos: number): string {
  const horas = Math.floor(minutos / 60);
  const resto = minutos % 60;
  return resto === 0 ? `${String(horas)} h` : `${String(horas)} h ${String(resto)} min`;
}
