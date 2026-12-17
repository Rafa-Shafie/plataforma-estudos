import type { TipoDeCard } from "../api/cliente";
import { MAXIMO_DE_ALTERNATIVAS, MINIMO_DE_ALTERNATIVAS, type Rascunho } from "./detalhes";

interface Props {
  tipo: TipoDeCard;
  valor: Rascunho;
  aoMudar: (novo: Rascunho) => void;
}

/** Os campos que só os tipos novos têm (ADR 0056). Pergunta e resposta não tem nenhum. */
export function CamposDoTipo({ tipo, valor, aoMudar }: Props) {
  if (tipo === "termo") {
    return (
      <>
        <label>
          Como funciona
          <textarea
            value={valor.comoFunciona}
            required
            rows={3}
            onChange={(e) => {
              aoMudar({ ...valor, comoFunciona: e.target.value });
            }}
          />
        </label>
        <label>
          Onde aparece
          <textarea
            value={valor.ondeAparece}
            required
            rows={3}
            onChange={(e) => {
              aoMudar({ ...valor, ondeAparece: e.target.value });
            }}
          />
        </label>
      </>
    );
  }
  if (tipo !== "multipla_escolha") return null;

  const { alternativas } = valor;
  return (
    <fieldset className="alternativas-editadas">
      <legend>Alternativas (marque a certa)</legend>
      {alternativas.map((alternativa, posicao) => (
        <div key={posicao} className="alternativa-editada">
          <input
            type="radio"
            name="alternativa-certa"
            aria-label={`Alternativa ${String(posicao + 1)} é a certa`}
            checked={valor.correta === posicao}
            onChange={() => {
              aoMudar({ ...valor, correta: posicao });
            }}
          />
          <input
            aria-label={`Alternativa ${String(posicao + 1)}`}
            value={alternativa}
            required
            onChange={(e) => {
              aoMudar({
                ...valor,
                alternativas: alternativas.map((a, i) => (i === posicao ? e.target.value : a)),
              });
            }}
          />
          {alternativas.length > MINIMO_DE_ALTERNATIVAS && (
            <button
              type="button"
              aria-label={`Tirar a alternativa ${String(posicao + 1)}`}
              onClick={() => {
                aoMudar({
                  ...valor,
                  alternativas: alternativas.filter((_, i) => i !== posicao),
                  correta:
                    valor.correta === posicao
                      ? 0
                      : valor.correta > posicao
                        ? valor.correta - 1
                        : valor.correta,
                });
              }}
            >
              Tirar
            </button>
          )}
        </div>
      ))}
      {alternativas.length < MAXIMO_DE_ALTERNATIVAS && (
        <button
          type="button"
          onClick={() => {
            aoMudar({ ...valor, alternativas: [...alternativas, ""] });
          }}
        >
          Mais uma alternativa
        </button>
      )}
    </fieldset>
  );
}
