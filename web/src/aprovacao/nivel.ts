// Os nomes que o Rafael lê para o nível do conceito (ADR 0034).
import type { NivelDoConceito } from "../api/cliente";

export const NIVEIS: Record<NivelDoConceito, string> = {
  basico: "Básico",
  intermediario: "Intermediário",
  avancado: "Avançado",
};

/** O valor escolhido no seletor; "Não definido" vira nulo. */
export function lerNivel(valor: string): NivelDoConceito | null {
  return valor in NIVEIS ? (valor as NivelDoConceito) : null;
}
