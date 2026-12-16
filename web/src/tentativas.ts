// Nomes e agrupamento das tentativas, usados na aprovação e nos erros (ADR 0054).
import type { Fonte, Tentativa, TipoDeErro } from "./api/cliente";

export const FONTES: Record<Fonte, string> = {
  fixacao: "Fixação",
  lista: "Lista",
  simulado: "Simulado",
  prova: "Prova",
};

export const TIPOS_DE_ERRO: Record<TipoDeErro, string> = {
  lacuna: "Lacuna (não sabia)",
  confusao: "Confusão (troquei por outro)",
  aplicacao: "Aplicação (errei ao usar)",
  interpretacao: "Interpretação (entendi errado)",
  descuido: "Descuido",
};

export interface Atividade {
  chave: string;
  titulo: string;
  tentativas: Tentativa[];
}

/** Junta as questões da mesma lista no mesmo dia, na ordem em que o servidor mandou. */
export function porAtividade(tentativas: readonly Tentativa[]): Atividade[] {
  const grupos = new Map<string, Atividade>();
  for (const t of tentativas) {
    const chave = `${t.fonte}|${t.atividade.toLowerCase()}|${t.feita_em}`;
    const [, mes = "", dia = ""] = t.feita_em.split("-");
    const grupo = grupos.get(chave) ?? {
      chave,
      titulo: `${FONTES[t.fonte]}: ${t.atividade} · ${dia}/${mes}`,
      tentativas: [],
    };
    grupo.tentativas.push(t);
    grupos.set(chave, grupo);
  }
  return [...grupos.values()];
}
