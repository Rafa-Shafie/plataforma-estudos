// A aba Conceitos (ADR 0030): os conceitos aprovados, os cards de cada um e o "Novo card".
import { useCallback, useEffect, useState, type ReactNode, type SyntheticEvent } from "react";

import {
  mensagemDe,
  type ApiDeConceitos,
  type CardDoConceito,
  type CardsDoConceito,
  type Conceito,
} from "../api/cliente";
import { CardLegivel } from "../cards/CardLegivel";
import { contar } from "../texto";
import { Prerequisitos } from "./Prerequisitos";

const SEM_AREA = "Sem área";

interface Props {
  api: ApiDeConceitos;
  /** Vem do endereço (#/conceitos/<id>); sem ele, a lista. */
  conceitoId: string | null;
  aoCriarCard?: () => void;
  /** Se a área é do espaço aberto (ADR 0064). Sem isso, a lista mostra tudo. */
  doEspaco?: (area: string | null) => boolean;
  seletor?: ReactNode;
}

const DE_TODOS = () => true;

type Carga<T> =
  { fase: "carregando" } | { fase: "pronta"; dados: T } | { fase: "falha"; mensagem: string };

/** Busca no servidor e permite repetir. `buscar` precisa ser estável (useCallback). */
function useCarga<T>(buscar: () => Promise<T>): [Carga<T>, () => void] {
  const [carga, setCarga] = useState<Carga<T>>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  useEffect(() => {
    let ignorar = false;
    buscar().then(
      (dados) => {
        if (!ignorar) setCarga({ fase: "pronta", dados });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [buscar, versao]);
  const repetir = useCallback(() => {
    setVersao((anterior) => anterior + 1);
  }, []);
  return [carga, repetir];
}

/** O total de cards de cada conceito é enfeite: se não vier, a lista funciona sem ele. */
function useTotais(api: ApiDeConceitos): Map<string, number> {
  const [totais, setTotais] = useState(new Map<string, number>());
  useEffect(() => {
    let ignorar = false;
    api.contarCardsPorConceito().then(
      (lista) => {
        if (!ignorar) setTotais(new Map(lista.map((item) => [item.conceito_id, item.total])));
      },
      () => undefined,
    );
    return () => {
      ignorar = true;
    };
  }, [api]);
  return totais;
}

interface Foco {
  areas: string[];
  /** Quantos cursos estão em foco; marcam-se em Aprender → Cursos. */
  cursos: number;
  erro: string | null;
  mudar: (area: string, emFoco: boolean) => void;
}

/** As áreas em foco (ADR 0059). Se não vierem, a lista funciona sem os botões. */
function useFoco(api: ApiDeConceitos): Foco | null {
  const [marcado, setMarcado] = useState<{ areas: string[]; cursos: string[] } | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [versao, setVersao] = useState(0);
  useEffect(() => {
    let ignorar = false;
    api.buscarFoco().then(
      (dados) => {
        if (!ignorar) setMarcado(dados);
      },
      () => undefined,
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao]);
  const mudar = useCallback(
    (area: string, emFoco: boolean) => {
      setErro(null);
      api.mudarFoco(area, emFoco).then(
        () => {
          setVersao((anterior) => anterior + 1);
        },
        (falha: unknown) => {
          setErro(mensagemDe(falha));
        },
      );
    },
    [api],
  );
  return marcado === null
    ? null
    : { areas: marcado.areas, cursos: marcado.cursos.length, erro, mudar };
}

export function Conceitos({ api, conceitoId, aoCriarCard, doEspaco = DE_TODOS, seletor }: Props) {
  const [conceitos, recarregar] = useCarga(useCallback(() => api.listarConceitos(), [api]));
  const totais = useTotais(api);
  const foco = useFoco(api);

  return (
    <main className="aprovacao">
      {conceitoId !== null && (
        <p className="voltar">
          <a href="#/conceitos">← Conceitos</a>
        </p>
      )}
      {conceitoId === null && (
        <header className="topo">
          <h1>Conceitos</h1>
        </header>
      )}
      {conceitoId === null && seletor}

      {conceitos.fase === "carregando" && <p role="status">Carregando…</p>}
      {conceitos.fase === "falha" && <Falha mensagem={conceitos.mensagem} aoTentar={recarregar} />}
      {conceitos.fase === "pronta" && conceitoId === null && (
        <Lista
          conceitos={conceitos.dados.filter((conceito) => doEspaco(conceito.area))}
          totais={totais}
          foco={foco && { ...foco, areas: foco.areas.filter(doEspaco) }}
        />
      )}
      {conceitos.fase === "pronta" && conceitoId !== null && (
        <Pagina
          key={conceitoId}
          api={api}
          conceito={conceitos.dados.find((conceito) => conceito.id === conceitoId)}
          conceitos={conceitos.dados}
          aoCriarCard={aoCriarCard}
        />
      )}
    </main>
  );
}

function Falha({ mensagem, aoTentar }: { mensagem: string; aoTentar: () => void }) {
  return (
    <section className="aviso">
      <p role="alert">{mensagem}</p>
      <button type="button" onClick={aoTentar}>
        Tentar de novo
      </button>
    </section>
  );
}

/** Sem acento e sem maiúscula, para a busca. */
function simplificar(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

interface PropsDaLista {
  conceitos: Conceito[];
  totais: Map<string, number>;
  foco: Foco | null;
}

function Lista({ conceitos, totais, foco }: PropsDaLista) {
  const [busca, setBusca] = useState("");

  if (conceitos.length === 0) {
    return (
      <p className="dica">
        Nenhum conceito aprovado ainda por aqui. Os propostos ficam na aba Aprovar.
      </p>
    );
  }

  const palavras = simplificar(busca).split(/\s+/).filter(Boolean);
  const achados = conceitos.filter((conceito) => {
    const onde = simplificar(`${conceito.nome} ${conceito.area ?? ""}`);
    return palavras.every((palavra) => onde.includes(palavra));
  });
  const areas = [...new Set(achados.map((conceito) => conceito.area ?? SEM_AREA))].sort((a, b) =>
    a.localeCompare(b, "pt-BR"),
  );

  return (
    <>
      <label className="busca">
        <span className="so-leitor">Buscar por nome ou área</span>
        <input
          type="search"
          placeholder="Buscar conceito ou área"
          value={busca}
          onChange={(e) => {
            setBusca(e.target.value);
          }}
        />
      </label>
      {foco !== null && <ResumoDoFoco foco={foco} />}
      {achados.length === 0 && <p className="dica">Nenhum conceito com essa busca.</p>}
      {areas.map((area, indice) => (
        <section key={area} className="grupo" aria-labelledby={`area-${String(indice)}`}>
          <div className="cabeca-da-area">
            <h2 id={`area-${String(indice)}`}>{area}</h2>
            {foco !== null && area !== SEM_AREA && (
              <button
                type="button"
                className="focar"
                aria-pressed={foco.areas.includes(area)}
                aria-label={`Foco em ${area}`}
                onClick={() => {
                  foco.mudar(area, !foco.areas.includes(area));
                }}
              >
                {foco.areas.includes(area) ? "Em foco" : "Focar"}
              </button>
            )}
          </div>
          <ul className="conceitos-da-area">
            {achados
              .filter((conceito) => (conceito.area ?? SEM_AREA) === area)
              .map((conceito) => (
                <li key={conceito.id}>
                  <a href={`#/conceitos/${conceito.id}`}>{conceito.nome}</a>
                  <span className="total-de-cards">
                    {contar(totais.get(conceito.id) ?? 0, "card", "cards")}
                  </span>
                </li>
              ))}
          </ul>
        </section>
      ))}
    </>
  );
}

/** O que está em foco, com saída para uma área que já não aparece na lista. */
function ResumoDoFoco({ foco }: { foco: Foco }) {
  return (
    <>
      {foco.cursos > 0 && (
        <p className="dica">
          {contar(foco.cursos, "curso", "cursos")} em foco (veja em{" "}
          <a href="#/aprender/cursos">Cursos</a>): os cards novos vêm dos conceitos ligados
          {foco.areas.length > 0 ? " e das áreas abaixo" : ""}.
        </p>
      )}
      {foco.areas.length === 0 ? (
        foco.cursos === 0 && (
          <p className="dica">
            Toque em “Focar” para os cards novos virem só das áreas do momento.
          </p>
        )
      ) : (
        <div className="em-foco">
          <p>{foco.cursos > 0 ? "Áreas em foco:" : "Os cards novos vêm só de:"}</p>
          <ul>
            {foco.areas.map((area) => (
              <li key={area}>
                <button
                  type="button"
                  aria-label={`Tirar do foco: ${area}`}
                  onClick={() => {
                    foco.mudar(area, false);
                  }}
                >
                  {area} ×
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {foco.erro !== null && (
        <p role="alert" className="erro">
          {foco.erro}
        </p>
      )}
    </>
  );
}

interface PropsDaPagina {
  api: ApiDeConceitos;
  conceito: Conceito | undefined;
  conceitos: Conceito[];
  aoCriarCard: (() => void) | undefined;
}

function Pagina({ api, conceito, conceitos, aoCriarCard }: PropsDaPagina) {
  if (conceito === undefined) return <p className="dica">Não achei esse conceito.</p>;
  return (
    <CardsDaPagina api={api} conceito={conceito} conceitos={conceitos} aoCriarCard={aoCriarCard} />
  );
}

function CardsDaPagina({
  api,
  conceito,
  conceitos,
  aoCriarCard,
}: PropsDaPagina & { conceito: Conceito }) {
  const buscar = useCallback(() => api.buscarCardsDoConceito(conceito.id), [api, conceito.id]);
  const [cards, recarregar] = useCarga(buscar);

  return (
    <>
      <header className="topo">
        <h1>{conceito.nome}</h1>
      </header>
      <p className="area">{conceito.area ?? SEM_AREA}</p>

      {cards.fase === "carregando" && <p role="status">Carregando…</p>}
      {cards.fase === "falha" && <Falha mensagem={cards.mensagem} aoTentar={recarregar} />}
      {cards.fase === "pronta" && <ListaDeCards lista={cards.dados} />}
      {cards.fase === "pronta" && (
        <Assunto api={api} conceitoId={conceito.id} lista={cards.dados} aoMudar={recarregar} />
      )}

      <Prerequisitos api={api} conceitoId={conceito.id} conceitos={conceitos} />

      <NovoCard
        criar={async (frente, verso) => {
          await api.criarCard(conceito.id, frente, verso);
          recarregar();
          aoCriarCard?.();
        }}
      />
    </>
  );
}

function ListaDeCards({ lista }: { lista: CardsDoConceito }) {
  const fora = [
    lista.suspensos > 0 ? contar(lista.suspensos, "suspenso", "suspensos") : null,
    lista.arquivados > 0 ? `${String(lista.arquivados)} no Arquivo` : null,
  ].filter((parte) => parte !== null);

  return (
    <>
      {lista.cards.length === 0 && <p className="dica">Nenhum card na revisão deste conceito.</p>}
      <ul className="cards-propostos">
        {lista.cards.map((card) => (
          <li key={card.id}>
            <Card card={card} />
          </li>
        ))}
      </ul>
      {fora.length > 0 && <p className="dica">Fora desta lista: {fora.join(" e ")}.</p>}
    </>
  );
}

interface PropsDoAssunto {
  api: ApiDeConceitos;
  conceitoId: string;
  lista: CardsDoConceito;
  aoMudar: () => void;
}

/** Tirar o assunto inteiro da revisão, e trazer de volta (ADR 0060). */
function Assunto({ api, conceitoId, lista, aoMudar }: PropsDoAssunto) {
  const [confirmando, setConfirmando] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const temAtivo = lista.cards.some((card) => card.situacao === "ativo");
  if (!temAtivo && lista.suspensos === 0) return null;

  async function mandar(acao: () => Promise<void>) {
    if (enviando) return;
    setEnviando(true);
    setErro(null);
    try {
      await acao();
      setConfirmando(false);
      aoMudar();
    } catch (falha) {
      setErro(mensagemDe(falha));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="assunto">
      {temAtivo &&
        (confirmando ? (
          <div className="confirmacao">
            <p>Saem da revisão todos os cards deste assunto. Nada é apagado.</p>
            <div className="acoes">
              <button
                type="button"
                className="perigo"
                disabled={enviando}
                onClick={() => void mandar(() => api.suspenderConceito(conceitoId))}
              >
                Sim, tirar o assunto
              </button>
              <button
                type="button"
                onClick={() => {
                  setConfirmando(false);
                }}
              >
                Cancelar
              </button>
            </div>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => {
              setConfirmando(true);
            }}
          >
            Não quero este assunto
          </button>
        ))}
      {lista.suspensos > 0 && (
        <>
          <button
            type="button"
            disabled={enviando}
            onClick={() => void mandar(() => api.reativarConceito(conceitoId))}
          >
            Trazer de volta os suspensos ({lista.suspensos})
          </button>
          <p className="dica">Volta também o que você marcou como “está errado”.</p>
        </>
      )}
      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
    </div>
  );
}

/** A resposta começa escondida: ver a página não pode entregar o card antes da revisão. */
function Card({ card }: { card: CardDoConceito }) {
  const [aberto, setAberto] = useState(false);
  return (
    <article className="card-proposto" aria-label={card.frente}>
      {card.situacao === "proposto" && <span className="selo">esperando aprovação</span>}
      <CardLegivel
        tipo={card.tipo}
        frente={card.frente}
        verso={card.verso}
        detalhes={card.detalhes}
        mostrarResposta={aberto}
      />
      <button
        type="button"
        className="ver-resposta"
        aria-expanded={aberto}
        onClick={() => {
          setAberto((antes) => !antes);
        }}
      >
        {aberto ? "Esconder resposta" : "Ver resposta"}
      </button>
    </article>
  );
}

function NovoCard({ criar }: { criar: (frente: string, verso: string) => Promise<void> }) {
  const [frente, setFrente] = useState("");
  const [verso, setVerso] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [criado, setCriado] = useState(false);

  async function enviar(evento: SyntheticEvent) {
    evento.preventDefault();
    if (enviando) return;
    setCriado(false);
    if (!frente.trim() || !verso.trim()) {
      setErro("Preencha a pergunta e a resposta.");
      return;
    }
    setErro(null);
    setEnviando(true);
    try {
      await criar(frente.trim(), verso.trim());
      setFrente("");
      setVerso("");
      setCriado(true);
    } catch (falha) {
      setErro(mensagemDe(falha));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <form
      className="formulario grupo novo-card"
      aria-label="Novo card"
      onSubmit={(evento) => {
        void enviar(evento);
      }}
    >
      <h2>Novo card</h2>
      <p className="dica">Ele nasce proposto e entra na revisão depois que você aprovar.</p>
      <label>
        Pergunta
        <textarea
          value={frente}
          rows={3}
          onChange={(e) => {
            setFrente(e.target.value);
          }}
        />
      </label>
      <label>
        Resposta
        <textarea
          value={verso}
          rows={3}
          onChange={(e) => {
            setVerso(e.target.value);
          }}
        />
      </label>
      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {criado && (
        <p role="status">
          Card criado. Ele está esperando na <a href="#/aprovar">aba Aprovar</a>.
        </p>
      )}
      <button type="submit" disabled={enviando}>
        Criar card
      </button>
    </form>
  );
}
