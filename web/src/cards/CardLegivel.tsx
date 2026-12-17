import type { DetalhesDoCard, TipoDeCard } from "../api/cliente";
import { alternativasDe, ROTULOS_DO_TIPO } from "./detalhes";

interface Props {
  tipo: TipoDeCard;
  frente: string;
  verso: string;
  detalhes?: DetalhesDoCard | undefined;
  /** Falso esconde a resposta: a página de um conceito não pode entregar o card. */
  mostrarResposta?: boolean;
}

/** O card como o Rafael o lê nas listas (aprovar, fora da revisão, conceito), de cada tipo. */
export function CardLegivel({ tipo, frente, verso, detalhes, mostrarResposta = true }: Props) {
  if (tipo === "pergunta_resposta") {
    return (
      <>
        <p className="frente">{frente}</p>
        {mostrarResposta && <p className="verso">{verso}</p>}
      </>
    );
  }

  const rotulos = ROTULOS_DO_TIPO[tipo];
  return (
    <>
      <span className="selo-do-tipo">{rotulos.nome}</span>
      <p className="frente">{frente}</p>
      {tipo === "multipla_escolha" && (
        <ol className="alternativas-lidas">
          {alternativasDe(detalhes).map((alternativa, posicao) => {
            const certa = mostrarResposta && posicao === detalhes?.correta;
            return (
              <li key={posicao} className={certa ? "certa" : undefined}>
                {alternativa}
                {certa && <span className="marca-da-certa"> (certa)</span>}
              </li>
            );
          })}
        </ol>
      )}
      {mostrarResposta && (
        <>
          <p className="verso">{verso}</p>
          {tipo === "termo" && (
            <dl className="camadas">
              <dt>Como funciona</dt>
              <dd>{detalhes?.como_funciona}</dd>
              <dt>Onde aparece</dt>
              <dd>{detalhes?.onde_aparece}</dd>
            </dl>
          )}
        </>
      )}
    </>
  );
}
