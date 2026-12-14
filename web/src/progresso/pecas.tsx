// Peças das telas Progresso e Retrospectiva (ADR 0049): textos, seção e linha de medida.
import type { ReactNode } from "react";

import type { Aproveitamento, Confianca, Faixa, Nota } from "../api/cliente";

export const FAIXAS: Record<Faixa, string> = {
  bem: "Bem",
  mais_ou_menos: "Mais ou menos",
  mal: "Mal",
  dados_insuficientes: "Dados insuficientes",
};

export const GRAUS: Record<Confianca, string> = {
  chutando: "Chutando",
  talvez: "Talvez",
  seguro: "Seguro",
  certeza: "Certeza",
};

export const NOTAS: [Nota, string][] = [
  ["errei", "Errei"],
  ["dificil", "Difícil"],
  ["bom", "Bom"],
  ["facil", "Fácil"],
];

/** "2026-12-14" vira "14/12", sem passar por fuso. */
export function diaEMes(data: string): string {
  const [, mes = "", dia = ""] = data.split("-");
  return `${dia}/${mes}`;
}

export function contar(quantos: number, um: string, varios: string): string {
  return `${String(quantos)} ${quantos === 1 ? um : varios}`;
}

export function Secao({
  id,
  titulo,
  children,
}: {
  id: string;
  titulo: string;
  children: ReactNode;
}) {
  return (
    <section className="grupo" aria-labelledby={id}>
      <h2 id={id} className="titulo-da-secao">
        {titulo}
      </h2>
      {children}
    </section>
  );
}

/** Com `semJulgar`, só avisa quando há pouco dado: nos graus de confiança não há bem nem mal. */
export function Medida({
  nome,
  medido,
  semJulgar = false,
}: {
  nome: string;
  medido: Aproveitamento;
  semJulgar?: boolean;
}) {
  const comFaixa = !semJulgar || medido.faixa === "dados_insuficientes";
  const contagem = `${String(medido.acertos)} de ${String(medido.respostas)}`;
  return (
    <li>
      <span>{nome}</span>
      <span className={`faixa faixa-${medido.faixa}`}>{comFaixa && FAIXAS[medido.faixa]}</span>
      <span className="numeros">
        {medido.percentual === null ? contagem : `${String(medido.percentual)}% · ${contagem}`}
      </span>
    </li>
  );
}

export function NotasDadas({ notas }: { notas: Record<Nota, number> }) {
  return (
    <dl className="notas-dadas">
      {NOTAS.map(([nota, nome]) => (
        <div key={nota}>
          <dt>{nome}</dt>
          <dd>{notas[nota]}</dd>
        </div>
      ))}
    </dl>
  );
}
