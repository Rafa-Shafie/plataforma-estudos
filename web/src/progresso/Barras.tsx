// Barras de uma série só, uma cor. Tocar numa barra mostra o valor dela na linha de baixo:
// o valor nunca depende do toque nem do mouse, porque a legenda de cada barra é o texto do botão.
import { useState } from "react";

export interface Barra {
  chave: string;
  /** O texto completo: "14/12: 8 respostas, 6 cards". */
  legenda: string;
  valor: number;
  /** O rótulo curto do eixo. */
  rotulo: string;
}

/** `rotuloEmCada`: um rótulo embaixo de cada barra; senão, só o primeiro e o último. */
export function Barras({
  barras,
  rotuloEmCada = false,
}: {
  barras: Barra[];
  rotuloEmCada?: boolean;
}) {
  const [escolhida, setEscolhida] = useState<string | null>(null);
  const primeira = barras[0];
  const ultima = barras[barras.length - 1];
  const atual = barras.find((b) => b.chave === escolhida) ?? ultima;
  const maior = Math.max(1, ...barras.map((b) => b.valor));
  return (
    <>
      <div className="barras">
        {barras.map((b) => (
          <button
            key={b.chave}
            type="button"
            aria-label={b.legenda}
            aria-pressed={atual?.chave === b.chave}
            title={b.legenda}
            onClick={() => {
              setEscolhida(b.chave);
            }}
          >
            <span style={{ height: `${String((b.valor / maior) * 100)}%` }} />
          </button>
        ))}
      </div>
      <div className={rotuloEmCada ? "eixo eixo-cada" : "eixo"} aria-hidden="true">
        {rotuloEmCada ? (
          barras.map((b) => <span key={b.chave}>{b.rotulo}</span>)
        ) : (
          <>
            <span>{primeira?.rotulo}</span>
            <span>{ultima !== primeira && ultima?.rotulo}</span>
          </>
        )}
      </div>
      {atual && <p className="dica">{atual.legenda}</p>}
    </>
  );
}
