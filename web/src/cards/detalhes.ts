// Os tipos de card além de pergunta e resposta (ADR 0056): rótulos, ordem das alternativas e a
// montagem dos campos extras. O servidor valida de novo; aqui é só para avisar antes de enviar.
import type { DetalhesDoCard, TipoDeCard } from "../api/cliente";

export const MINIMO_DE_ALTERNATIVAS = 3;
export const MAXIMO_DE_ALTERNATIVAS = 5;

interface Rotulos {
  nome: string;
  frente: string;
  verso: string;
}

export const ROTULOS_DO_TIPO: Record<TipoDeCard, Rotulos> = {
  pergunta_resposta: { nome: "Pergunta e resposta", frente: "Frente", verso: "Verso" },
  multipla_escolha: { nome: "Múltipla escolha", frente: "Enunciado", verso: "Explicação da certa" },
  termo: { nome: "Termo", frente: "Termo", verso: "O que é" },
};

/** As alternativas de um card de múltipla escolha, na ordem em que foram escritas. */
export function alternativasDe(detalhes: DetalhesDoCard | undefined): string[] {
  return detalhes?.alternativas ?? [];
}

/**
 * A ordem em que as alternativas aparecem na revisão: sempre a mesma para a mesma `semente`
 * (o card e o dia), e outra no dia seguinte, para a posição da certa não virar dica.
 */
export function embaralhar(quantas: number, semente: string): number[] {
  let estado = 2166136261;
  for (const letra of semente) {
    estado = Math.imul(estado ^ letra.charCodeAt(0), 16777619) >>> 0;
  }
  const proximo = (): number => {
    // mulberry32
    estado = (estado + 0x6d2b79f5) >>> 0;
    let t = estado;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const ordem = Array.from({ length: quantas }, (_, i) => i);
  for (let i = quantas - 1; i > 0; i--) {
    const j = Math.floor(proximo() * (i + 1));
    [ordem[i], ordem[j]] = [ordem[j] as number, ordem[i] as number];
  }
  return ordem;
}

/** O que o formulário de edição guarda enquanto o Rafael digita. */
export interface Rascunho {
  alternativas: string[];
  correta: number;
  comoFunciona: string;
  ondeAparece: string;
}

export function rascunhoDe(detalhes: DetalhesDoCard | undefined): Rascunho {
  const alternativas = alternativasDe(detalhes);
  return {
    alternativas: alternativas.length > 0 ? alternativas : ["", "", ""],
    correta: detalhes?.correta ?? 0,
    comoFunciona: detalhes?.como_funciona ?? "",
    ondeAparece: detalhes?.onde_aparece ?? "",
  };
}

export type Montagem =
  { ok: true; detalhes: DetalhesDoCard | undefined } | { ok: false; erro: string };

export function montarDetalhes(tipo: TipoDeCard, rascunho: Rascunho): Montagem {
  if (tipo === "pergunta_resposta") return { ok: true, detalhes: undefined };
  if (tipo === "termo") {
    const como = rascunho.comoFunciona.trim();
    const onde = rascunho.ondeAparece.trim();
    if (!como || !onde) return { ok: false, erro: "Preencha as três camadas do termo." };
    return { ok: true, detalhes: { como_funciona: como, onde_aparece: onde } };
  }
  const alternativas = rascunho.alternativas.map((a) => a.trim());
  if (alternativas.some((a) => !a)) {
    return { ok: false, erro: "Nenhuma alternativa pode ficar em branco." };
  }
  const distintas = new Set(alternativas.map((a) => a.replace(/\s+/g, " ").toLowerCase()));
  if (distintas.size !== alternativas.length) {
    return { ok: false, erro: "As alternativas não podem se repetir." };
  }
  if (rascunho.correta < 0 || rascunho.correta >= alternativas.length) {
    return { ok: false, erro: "Marque qual alternativa é a certa." };
  }
  return { ok: true, detalhes: { alternativas, correta: rascunho.correta } };
}
