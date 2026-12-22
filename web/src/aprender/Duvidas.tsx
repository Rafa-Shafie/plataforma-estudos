// O diário de dúvidas (ADR 0053): perguntas de entendimento que surgiram estudando. Nada aqui
// vira card nem entra em nota. O assistente só anota; resolver e descartar é com o Rafael.
import { useEffect, useRef, useState } from "react";

import {
  mensagemDe,
  type ApiDeDuvidas,
  type Conceito,
  type Duvida,
  type DuvidaRegistrada,
} from "../api/cliente";
import { ChaveDeAprender } from "../Chave";
import { DIA, ORIGENS } from "./comum";

type Carga =
  | { fase: "carregando" }
  | { fase: "pronta"; duvidas: Duvida[] }
  | { fase: "falha"; mensagem: string };

const AVISOS_DO_REGISTRO: Record<DuvidaRegistrada["desfecho"], string | null> = {
  criada: null,
  ja_registrada: "Essa dúvida já estava no diário: nada mudou.",
  descartada: "Você já descartou essa pergunta. Para voltar, restaure em Descartadas.",
};

interface AcoesDaDuvida {
  resolver: (duvida: Duvida, entendimento: string) => void;
  reabrir: (duvida: Duvida) => void;
  descartar: (duvida: Duvida) => void;
}

export function Duvidas({ api }: { api: ApiDeDuvidas }) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [recemDescartada, setRecemDescartada] = useState<Duvida | null>(null);
  const emAndamento = useRef(false);

  useEffect(() => {
    let ignorar = false;
    api.buscarDuvidas().then(
      (duvidas) => {
        if (!ignorar) setCarga({ fase: "pronta", duvidas });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao]);

  // Uma mudança por vez: a lista é recarregada antes da próxima.
  const executar = <T,>(acao: () => Promise<T>, aoDarCerto?: (resultado: T) => void) => {
    if (emAndamento.current) return;
    emAndamento.current = true;
    setOcupado(true);
    setErro(null);
    setAviso(null);
    void acao()
      .then(
        (resultado) => {
          aoDarCerto?.(resultado);
          setVersao((anterior) => anterior + 1);
        },
        (falha: unknown) => {
          setErro(mensagemDe(falha));
        },
      )
      .finally(() => {
        emAndamento.current = false;
        setOcupado(false);
      });
  };

  const anotar = (pergunta: string, conceitoId: string | null, limpar: () => void) => {
    executar(
      () => api.anotarDuvida(pergunta, conceitoId),
      ({ desfecho }) => {
        setAviso(AVISOS_DO_REGISTRO[desfecho]);
        limpar();
      },
    );
  };
  const acoes: AcoesDaDuvida = {
    resolver: (duvida, entendimento) => {
      executar(() => api.resolverDuvida(duvida.duvida_id, entendimento));
    },
    reabrir: (duvida) => {
      executar(() => api.reabrirDuvida(duvida.duvida_id));
    },
    descartar: (duvida) => {
      executar(
        () => api.descartarDuvida(duvida.duvida_id),
        () => {
          setRecemDescartada(duvida);
        },
      );
    },
  };
  const restaurar = (duvidaId: string) => {
    executar(
      () => api.restaurarDuvida(duvidaId),
      () => {
        setRecemDescartada(null);
      },
    );
  };

  const duvidas = carga.fase === "pronta" ? carga.duvidas : [];
  const noDiario = duvidas.filter((d) => d.descartada_em === null);
  const abertas = noDiario.filter((d) => d.resolvida_em === null);
  const resolvidas = noDiario.filter((d) => d.resolvida_em !== null);
  const descartadas = duvidas.filter((d) => d.descartada_em !== null);

  return (
    <main className="aprovacao">
      <header className="topo">
        <h1>Aprender</h1>
      </header>
      <ChaveDeAprender parte="duvidas" />

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {recemDescartada !== null && (
        <div role="status" className="desfazer">
          <span>Dúvida descartada: “{recemDescartada.pergunta}”</span>
          <button
            type="button"
            disabled={ocupado}
            onClick={() => {
              restaurar(recemDescartada.duvida_id);
            }}
          >
            Desfazer
          </button>
        </div>
      )}
      <NovaDuvida api={api} ocupado={ocupado} anotar={anotar} />
      {aviso !== null && (
        <p role="status" className="dica">
          {aviso}
        </p>
      )}
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {carga.fase === "pronta" && noDiario.length === 0 && (
        <p className="dica">
          Nenhuma dúvida anotada. Anote aqui o que ficou sem entender, ou peça ao ChatGPT ou ao
          Claude para anotar.
        </p>
      )}
      <Secao id="abertas" titulo="Abertas" duvidas={abertas} ocupado={ocupado} acoes={acoes} />
      <Secao
        id="resolvidas"
        titulo="Resolvidas"
        duvidas={resolvidas}
        ocupado={ocupado}
        acoes={acoes}
      />
      {descartadas.length > 0 && (
        <details className="descartados">
          <summary>Descartadas ({descartadas.length})</summary>
          <p className="dica">Fora do diário. O assistente não anota essas perguntas de novo.</p>
          <ul>
            {descartadas.map((duvida) => (
              <li key={duvida.duvida_id}>
                <span>{duvida.pergunta}</span>
                <button
                  type="button"
                  aria-label={`Restaurar ${duvida.pergunta}`}
                  disabled={ocupado}
                  onClick={() => {
                    restaurar(duvida.duvida_id);
                  }}
                >
                  Restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </main>
  );
}

interface PropsDaNova {
  api: ApiDeDuvidas;
  ocupado: boolean;
  anotar: (pergunta: string, conceitoId: string | null, limpar: () => void) => void;
}

function NovaDuvida({ api, ocupado, anotar }: PropsDaNova) {
  const [pergunta, setPergunta] = useState("");
  const [conceitoId, setConceitoId] = useState("");
  const [conceitos, setConceitos] = useState<Conceito[]>([]);

  useEffect(() => {
    let ignorar = false;
    api.listarConceitos().then(
      (lista) => {
        if (!ignorar) setConceitos(lista);
      },
      // Sem a lista, a dúvida só fica sem conceito.
      () => undefined,
    );
    return () => {
      ignorar = true;
    };
  }, [api]);

  return (
    <form
      className="grupo formulario"
      aria-label="Nova dúvida"
      onSubmit={(e) => {
        e.preventDefault();
        anotar(pergunta, conceitoId === "" ? null : conceitoId, () => {
          setPergunta("");
          setConceitoId("");
        });
      }}
    >
      <label>
        Sua dúvida
        <textarea
          value={pergunta}
          rows={2}
          maxLength={500}
          onChange={(e) => {
            setPergunta(e.target.value);
          }}
        />
      </label>
      {conceitos.length > 0 && (
        <label>
          Conceito (opcional)
          <select
            value={conceitoId}
            onChange={(e) => {
              setConceitoId(e.target.value);
            }}
          >
            <option value="">Nenhum</option>
            {conceitos.map((conceito) => (
              <option key={conceito.id} value={conceito.id}>
                {conceito.nome}
              </option>
            ))}
          </select>
        </label>
      )}
      <button type="submit" disabled={ocupado || pergunta.trim() === ""}>
        Anotar
      </button>
    </form>
  );
}

interface PropsDaSecao {
  id: string;
  titulo: string;
  duvidas: Duvida[];
  ocupado: boolean;
  acoes: AcoesDaDuvida;
}

function Secao({ id, titulo, duvidas, ocupado, acoes }: PropsDaSecao) {
  if (duvidas.length === 0) return null;
  return (
    <section className="secao-solta" aria-labelledby={`duvidas-${id}`}>
      <h2 id={`duvidas-${id}`} className="titulo-da-secao">
        {titulo}
      </h2>
      <ul className="cards-propostos">
        {duvidas.map((duvida) => (
          <li key={duvida.duvida_id}>
            <ItemDeDuvida duvida={duvida} ocupado={ocupado} acoes={acoes} />
          </li>
        ))}
      </ul>
    </section>
  );
}

interface PropsDoItem {
  duvida: Duvida;
  ocupado: boolean;
  acoes: AcoesDaDuvida;
}

function ItemDeDuvida({ duvida, ocupado, acoes }: PropsDoItem) {
  const [passo, setPasso] = useState<"parado" | "resolvendo" | "descartando">("parado");
  const [entendimento, setEntendimento] = useState("");
  const resolvida = duvida.resolvida_em !== null;
  const voltar = () => {
    setPasso("parado");
  };
  return (
    <article className="card-proposto" aria-label={duvida.pergunta}>
      <h3 className="frente">{duvida.pergunta}</h3>
      {duvida.entendimento !== null && (
        <p className="porque">
          {resolvida ? "O que você entendeu: " : "Você tinha escrito: "}
          {duvida.entendimento}
        </p>
      )}
      <p className="dica">{rodape(duvida)}</p>
      {duvida.conceito !== null && <span className="selo selo-neutro">{duvida.conceito}</span>}
      {passo === "parado" && (
        <div className="acoes">
          {resolvida ? (
            <button
              type="button"
              disabled={ocupado}
              onClick={() => {
                acoes.reabrir(duvida);
              }}
            >
              Reabrir
            </button>
          ) : (
            <button
              type="button"
              disabled={ocupado}
              onClick={() => {
                setEntendimento(duvida.entendimento ?? "");
                setPasso("resolvendo");
              }}
            >
              Resolver
            </button>
          )}
          <button
            type="button"
            className="perigo"
            disabled={ocupado}
            onClick={() => {
              setPasso("descartando");
            }}
          >
            Descartar
          </button>
        </div>
      )}
      {passo === "resolvendo" && (
        <form
          className="formulario"
          onSubmit={(e) => {
            e.preventDefault();
            voltar();
            acoes.resolver(duvida, entendimento);
          }}
        >
          <label>
            O que você entendeu (opcional)
            <textarea
              value={entendimento}
              rows={2}
              maxLength={500}
              onChange={(e) => {
                setEntendimento(e.target.value);
              }}
            />
          </label>
          <div className="acoes">
            <button type="submit" className="principal" disabled={ocupado}>
              Marcar como resolvida
            </button>
            <button type="button" onClick={voltar}>
              Cancelar
            </button>
          </div>
        </form>
      )}
      {passo === "descartando" && (
        <div className="confirmacao">
          <p>Descartar esta dúvida? Ela sai do diário, e o assistente não anota de novo.</p>
          <div className="acoes">
            <button
              type="button"
              className="perigo"
              disabled={ocupado}
              onClick={() => {
                voltar();
                acoes.descartar(duvida);
              }}
            >
              Confirmar descarte
            </button>
            <button type="button" onClick={voltar}>
              Cancelar
            </button>
          </div>
        </div>
      )}
    </article>
  );
}

// "Outro" sem nome é o que ele mesmo escreveu na tela: não diz nada e fica de fora.
function rodape(duvida: Duvida): string {
  const dia = DIA.format(new Date(duvida.registrada_em));
  const origem = ORIGENS[duvida.origem];
  if (duvida.origem_detalhe !== null) {
    return `${origem}: ${duvida.origem_detalhe} · anotada em ${dia}`;
  }
  return duvida.origem === "outro" ? `Anotada em ${dia}` : `${origem} · anotada em ${dia}`;
}
