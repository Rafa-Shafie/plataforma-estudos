// O que as duas partes da aba Aprender mostram do mesmo jeito.
import type { TipoDeOrigem } from "../api/cliente";

export const ORIGENS: Record<TipoDeOrigem, string> = {
  projeto: "Projeto",
  curso: "Curso",
  livro: "Livro",
  artigo: "Artigo",
  conversa: "Conversa",
  outro: "Outro",
};

export const DIA = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" });
