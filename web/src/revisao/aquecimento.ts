// "Pular aquecimento" vale até o fim do dia de estudo, neste aparelho (ADR 0062) e só naquele
// espaço (ADR 0064).
const chave = (espacoId: string | undefined) =>
  espacoId === undefined ? "sabia:aquecimento-pulado" : `sabia:aquecimento-pulado:${espacoId}`;

export function lembrarQuePulou(dia: string, espacoId?: string): void {
  try {
    localStorage.setItem(chave(espacoId), dia);
  } catch {
    // Sem armazenamento (aba privada), o aquecimento só volta a ser oferecido.
  }
}

export function jaPulou(dia: string, espacoId?: string): boolean {
  try {
    return localStorage.getItem(chave(espacoId)) === dia;
  } catch {
    return false;
  }
}
