// "Pular aquecimento" vale até o fim do dia de estudo, neste aparelho (ADR 0062).
const CHAVE = "sabia:aquecimento-pulado";

export function lembrarQuePulou(dia: string): void {
  try {
    localStorage.setItem(CHAVE, dia);
  } catch {
    // Sem armazenamento (aba privada), o aquecimento só volta a ser oferecido.
  }
}

export function jaPulou(dia: string): boolean {
  try {
    return localStorage.getItem(CHAVE) === dia;
  } catch {
    return false;
  }
}
