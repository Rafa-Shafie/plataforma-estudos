// Claro ou escuro: sem escolha guardada, segue o aparelho (ADR 0057).
export type Tema = "claro" | "escuro";

const CHAVE = "sabia.tema";

export function temaGuardado(): Tema | null {
  try {
    const valor = localStorage.getItem(CHAVE);
    return valor === "claro" || valor === "escuro" ? valor : null;
  } catch {
    return null;
  }
}

export function temaDoAparelho(): Tema {
  return typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "escuro"
    : "claro";
}

export function aplicarTema(tema: Tema | null): void {
  if (tema === null) delete document.documentElement.dataset.tema;
  else document.documentElement.dataset.tema = tema;
}

export function guardarTema(tema: Tema): void {
  try {
    localStorage.setItem(CHAVE, tema);
  } catch {
    // Sem armazenamento (aba privada): vale só enquanto a tela está aberta.
  }
  aplicarTema(tema);
}
