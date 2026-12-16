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

/** Quantas decisões esperam o Rafael: cada conceito proposto e cada card proposto. */
export function contarPendentes(
  propostas: readonly { situacao: string; cards: readonly unknown[] }[],
): number {
  return propostas.reduce(
    (total, proposta) => total + (proposta.situacao === "proposto" ? 1 : 0) + proposta.cards.length,
    0,
  );
}

/** Os resultados de lista e simulado que esperam confirmação. */
export function contarResultados(tentativas: readonly { situacao: string }[]): number {
  return tentativas.filter((t) => t.situacao === "proposta").length;
}
