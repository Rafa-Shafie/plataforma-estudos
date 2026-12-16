// Os resultados de lista, simulado e prova que um assistente registrou e esperam o Rafael
// (ADR 0054). Nada conta antes de confirmar; o enunciado nunca chega aqui.
import type { ApiDeTentativas, Conceito, Tentativa, TipoDeErro } from "../api/cliente";
import { contar } from "../texto";
import { porAtividade, TIPOS_DE_ERRO } from "../tentativas";
import type { Executar } from "./Aprovacao";

interface Props {
  tentativas: Tentativa[];
  conceitos: Conceito[];
  api: ApiDeTentativas;
  ocupado: boolean;
  executar: Executar;
}

export function Resultados({ tentativas, conceitos, api, ocupado, executar }: Props) {
  const esperando = tentativas.filter((t) => t.situacao === "proposta");
  const descartadas = tentativas.filter((t) => t.situacao === "descartada");
  return (
    <>
      {porAtividade(esperando).map((atividade) => {
        const prontas = atividade.tentativas.filter((t) => t.conceito_aprovado);
        return (
          <section key={atividade.chave} className="grupo" aria-label={atividade.titulo}>
            <h2 className="titulo-da-secao">{atividade.titulo}</h2>
            <p className="dica">Resultados para confirmar. Só contam depois disso.</p>
            <ul className="cards-propostos">
              {atividade.tentativas.map((tentativa) => (
                <li key={tentativa.tentativa_id}>
                  <Questao
                    tentativa={tentativa}
                    conceitos={conceitos}
                    api={api}
                    ocupado={ocupado}
                    executar={executar}
                  />
                </li>
              ))}
            </ul>
            {prontas.length > 1 && (
              <div className="acoes">
                <button
                  type="button"
                  className="principal"
                  disabled={ocupado}
                  onClick={() => {
                    void executar(() =>
                      api.confirmarTentativas(prontas.map((t) => t.tentativa_id)),
                    );
                  }}
                >
                  Confirmar {contar(prontas.length, "questão", "questões")}
                </button>
              </div>
            )}
          </section>
        );
      })}
      {descartadas.length > 0 && (
        <details className="descartados">
          <summary>Resultados descartados ({descartadas.length})</summary>
          <ul>
            {descartadas.map((t) => (
              <li key={t.tentativa_id}>
                <span>
                  {t.atividade}, questão {t.questao}
                </span>
                <button
                  type="button"
                  aria-label={`Restaurar ${t.atividade}, questão ${String(t.questao)}`}
                  disabled={ocupado}
                  onClick={() => {
                    void executar(() => api.restaurarTentativa(t.tentativa_id));
                  }}
                >
                  Restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

type PropsDaQuestao = Omit<Props, "tentativas"> & { tentativa: Tentativa };

function Questao({ tentativa, conceitos, api, ocupado, executar }: PropsDaQuestao) {
  const nome = `Questão ${String(tentativa.questao)}`;
  const conhecido = conceitos.some((c) => c.id === tentativa.conceito_id);
  const corrigir = (mudanca: {
    conceito_id?: string;
    acertou?: boolean;
    tipo_de_erro?: TipoDeErro | null;
  }) => {
    const nova = {
      conceito_id: tentativa.conceito_id,
      acertou: tentativa.acertou,
      tipo_de_erro: tentativa.tipo_de_erro,
      ...mudanca,
    };
    // Questão certa não tem tipo de erro.
    if (nova.acertou) nova.tipo_de_erro = null;
    void executar(() => api.corrigirTentativa(tentativa.tentativa_id, nova));
  };
  return (
    <article className="card-proposto" aria-label={nome}>
      <h3 className="frente">{nome}</h3>
      <div className="escolhas">
        <label>
          Conceito
          <select
            value={tentativa.conceito_id}
            disabled={ocupado}
            onChange={(e) => {
              corrigir({ conceito_id: e.target.value });
            }}
          >
            {!conhecido && (
              <option value={tentativa.conceito_id}>{tentativa.conceito ?? "Sem nome"}</option>
            )}
            {conceitos.map((c) => (
              <option key={c.id} value={c.id}>
                {c.nome}
              </option>
            ))}
          </select>
        </label>
        <label>
          Resultado
          <select
            value={tentativa.acertou ? "acertei" : "errei"}
            disabled={ocupado}
            onChange={(e) => {
              corrigir({ acertou: e.target.value === "acertei" });
            }}
          >
            <option value="acertei">Acertei</option>
            <option value="errei">Errei</option>
          </select>
        </label>
        {!tentativa.acertou && (
          <label>
            Tipo de erro
            <select
              value={tentativa.tipo_de_erro ?? ""}
              disabled={ocupado}
              onChange={(e) => {
                const valor = e.target.value;
                corrigir({ tipo_de_erro: valor === "" ? null : (valor as TipoDeErro) });
              }}
            >
              <option value="">Não sei dizer</option>
              {Object.entries(TIPOS_DE_ERRO).map(([valor, texto]) => (
                <option key={valor} value={valor}>
                  {texto}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {!tentativa.conceito_aprovado && (
        <p className="retido">Aprove o conceito “{tentativa.conceito}” antes de confirmar.</p>
      )}
      <div className="acoes">
        <button
          type="button"
          disabled={ocupado || !tentativa.conceito_aprovado}
          onClick={() => {
            void executar(() => api.confirmarTentativas([tentativa.tentativa_id]));
          }}
        >
          Confirmar
        </button>
        <button
          type="button"
          className="perigo"
          disabled={ocupado}
          onClick={() => {
            void executar(() => api.descartarTentativa(tentativa.tentativa_id));
          }}
        >
          Descartar
        </button>
      </div>
    </article>
  );
}
