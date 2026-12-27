// Monta o pedido do formulário "Novo conceito". O servidor valida de novo (ADR 0025); aqui é só
// para avisar antes de enviar.
import type { NivelDoConceito, PropostaNova } from "../api/cliente";

export interface LinhaDeCard {
  chave: number;
  frente: string;
  verso: string;
}

export type Montagem = { ok: true; proposta: PropostaNova } | { ok: false; erro: string };

export function montarProposta(
  nome: string,
  area: string,
  linhas: readonly LinhaDeCard[],
  nivel: NivelDoConceito | null = null,
): Montagem {
  if (!nome.trim()) return { ok: false, erro: "Dê um nome ao conceito." };
  const cards = [];
  for (const linha of linhas) {
    const frente = linha.frente.trim();
    const verso = linha.verso.trim();
    if (!frente && !verso) continue; // linha em branco: ignora
    if (!frente || !verso) return { ok: false, erro: "Cada card precisa de frente e verso." };
    cards.push({ frente, verso });
  }
  const proposta: PropostaNova = { nome: nome.trim(), area: area.trim() || null, cards };
  if (nivel !== null) proposta.nivel = nivel;
  return { ok: true, proposta };
}

interface CardQueEspera {
  retido_por?: string | null;
  aguarda_conferencia?: boolean;
}

interface Proposta {
  situacao: string;
  cards: readonly CardQueEspera[];
}

/**
 * Quantas decisões esperam o Rafael: cada conceito proposto e cada card proposto. Com a
 * aprovação automática ligada, o retido e o que espera a conferência não cobram (ADR 0060).
 */
export function contarPendentes(propostas: readonly Proposta[], automatica = false): number {
  return propostas.reduce((total, { situacao, cards }) => {
    const cobram = automatica
      ? cards.filter((card) => card.retido_por == null && card.aguarda_conferencia !== true)
      : cards;
    const conceito = situacao === "proposto" && (cards.length === 0 || cobram.length > 0);
    return total + (conceito ? 1 : 0) + cobram.length;
  }, 0);
}

/** Separa o que a aprovação automática deixou de fora: nada ali espera o Rafael (ADR 0060). */
export function separarRetidas<P extends Proposta>(
  propostas: readonly P[],
  automatica: boolean,
): { esperando: P[]; retidas: P[] } {
  const retida = ({ cards }: P) =>
    automatica && cards.length > 0 && cards.every((card) => card.retido_por != null);
  return {
    esperando: propostas.filter((proposta) => !retida(proposta)),
    retidas: propostas.filter(retida),
  };
}

/** Tudo o que a aba Aprovar pode cobrar, de todos os espaços. */
export interface Espera {
  propostas: readonly (Proposta & { conceito_id: string; area: string | null })[];
  tentativas: readonly { situacao: string; conceito_id: string }[];
  /** Os aprovados: dizem a área de cada resultado. */
  conceitos: readonly { id: string; area: string | null }[];
  automatica: boolean;
}

type DoEspaco = (area: string | null) => boolean;

/** Os resultados cujo conceito é do espaço; o conceito que não se acha conta como sem área. */
export function tentativasDoEspaco<T extends { conceito_id: string }>(
  tentativas: readonly T[],
  { propostas, conceitos }: Pick<Espera, "propostas" | "conceitos">,
  doEspaco: DoEspaco,
): T[] {
  const areas = new Map([
    ...propostas.map((p) => [p.conceito_id, p.area] as const),
    ...conceitos.map((c) => [c.id, c.area] as const),
  ]);
  return tentativas.filter((t) => doEspaco(areas.get(t.conceito_id) ?? null));
}

/** Quantas decisões esperam num espaço (ADR 0064). */
export function contarEspera(espera: Espera, doEspaco: DoEspaco = () => true): number {
  return (
    contarPendentes(
      espera.propostas.filter((p) => doEspaco(p.area)),
      espera.automatica,
    ) + contarResultados(tentativasDoEspaco(espera.tentativas, espera, doEspaco))
  );
}

/** Os resultados de lista e simulado que esperam confirmação. */
export function contarResultados(tentativas: readonly { situacao: string }[]): number {
  return tentativas.filter((t) => t.situacao === "proposta").length;
}
