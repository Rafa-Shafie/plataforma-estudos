import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ReactNode,
  type SyntheticEvent,
} from "react";

import {
  mensagemDe,
  type ApiDeAprovacao,
  type ApiDeTentativas,
  type Conceito,
  type Tentativa,
  type Arquivo,
  type Automacao,
  type CardDaProposta,
  type CardSuspenso,
  type DetalhesDoCard,
  type NivelDoConceito,
  type PropostaNova,
  type PropostasDoConceito,
  type TipoDeCard,
} from "../api/cliente";
import { CamposDoTipo } from "../cards/CamposDoTipo";
import { CardLegivel } from "../cards/CardLegivel";
import { montarDetalhes, rascunhoDe, ROTULOS_DO_TIPO } from "../cards/detalhes";
import { contar } from "../texto";
import { SecaoDoArquivo } from "./Arquivo";
import { AprovarTudo, EntrouSozinho, Interruptor, UltimoLote } from "./Automacao";
import {
  contarResultados,
  montarProposta,
  separarRetidas,
  tentativasDoEspaco,
  type Espera,
  type LinhaDeCard,
} from "./formulario";
import { lerNivel, NIVEIS } from "./nivel";
import { Resultados } from "./Resultados";

type Carga =
  | { fase: "carregando" }
  | {
      fase: "pronta";
      propostas: PropostasDoConceito[];
      suspensos: CardSuspenso[];
      automacao: Automacao;
      arquivo: Arquivo;
      tentativas: Tentativa[];
      conceitos: Conceito[];
    }
  | { fase: "falha"; mensagem: string };

/** Roda uma ação no servidor e recarrega a lista. Devolve se deu certo. */
export type Executar = (acao: () => Promise<void>) => Promise<boolean>;

interface Props {
  api: ApiDeAprovacao & ApiDeTentativas;
  /** A cada carga, o que espera em todos os espaços: o contador da aba sai daqui. */
  aoCarregar?: (espera: Espera) => void;
  /** Se a área é do espaço aberto (ADR 0064). Sem isso, a tela mostra tudo. */
  doEspaco?: (area: string | null) => boolean;
  /** A área que o “+ Conceito” sugere, para ele nascer no espaço aberto. */
  areaSugerida?: string;
  seletor?: ReactNode;
}

const DE_TODOS = () => true;

/** A tela de aprovação: o que a IA (ou o próprio Rafael) propôs, agrupado por conceito. */
export function Aprovacao({
  api,
  aoCarregar,
  doEspaco = DE_TODOS,
  areaSugerida = "",
  seletor,
}: Props) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [criando, setCriando] = useState(false);
  const emAndamento = useRef(false);

  useEffect(() => {
    let ignorar = false;
    Promise.all([
      api.listarPropostas(),
      api.listarSuspensos(),
      api.buscarAutomacao(),
      api.buscarArquivo(),
      api.buscarTentativas(),
      api.listarConceitos(),
    ]).then(
      ([propostas, suspensos, automacao, arquivo, tentativas, conceitos]) => {
        if (ignorar) return;
        setCarga({
          fase: "pronta",
          propostas,
          suspensos,
          automacao,
          arquivo,
          tentativas,
          conceitos,
        });
        aoCarregar?.({ propostas, tentativas, conceitos, automatica: automacao.ligada });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao, aoCarregar]);

  const recarregar = useCallback(() => {
    setVersao((anterior) => anterior + 1);
  }, []);

  const executar = useCallback<Executar>(
    async (acao) => {
      // Uma decisão por vez: clique duplo não manda o mesmo pedido duas vezes.
      if (emAndamento.current) return false;
      emAndamento.current = true;
      setOcupado(true);
      setErro(null);
      try {
        await acao();
        recarregar();
        return true;
      } catch (falha) {
        setErro(mensagemDe(falha));
        return false;
      } finally {
        emAndamento.current = false;
        setOcupado(false);
      }
    },
    [recarregar],
  );

  const { esperando, retidas } =
    carga.fase === "pronta"
      ? separarRetidas(
          carga.propostas.filter((proposta) => doEspaco(proposta.area)),
          carga.automacao.ligada,
        )
      : { esperando: [], retidas: [] };
  const tentativas =
    carga.fase === "pronta" ? tentativasDoEspaco(carga.tentativas, carga, doEspaco) : [];
  const entraram =
    carga.fase === "pronta" ? carga.automacao.entraram.filter((e) => doEspaco(e.area)) : [];
  const suspensos = carga.fase === "pronta" ? carga.suspensos.filter((c) => doEspaco(c.area)) : [];

  return (
    <main className="aprovacao">
      <header className="topo">
        <h1>Aprovação</h1>
        {!criando && (
          <button
            type="button"
            className="compacto"
            aria-label="Novo conceito"
            onClick={() => {
              setCriando(true);
            }}
          >
            + Conceito
          </button>
        )}
      </header>
      {seletor}

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      {criando && (
        <FormularioDeProposta
          areaSugerida={areaSugerida}
          ocupado={ocupado}
          aoEnviar={async (proposta) => {
            if (await executar(() => api.proporConceitoComCards(proposta))) setCriando(false);
          }}
          aoCancelar={() => {
            setCriando(false);
          }}
        />
      )}

      {carga.fase === "carregando" && <p role="status">Carregando…</p>}

      {carga.fase === "falha" && (
        <section className="aviso">
          <p role="alert">{carga.mensagem}</p>
          <button type="button" onClick={recarregar}>
            Tentar de novo
          </button>
        </section>
      )}

      {carga.fase === "pronta" && (
        <>
          <Interruptor
            ligada={carga.automacao.ligada}
            conferencia={carga.automacao.conferencia}
            esperando={carga.automacao.esperando_conferencia}
            api={api}
            ocupado={ocupado}
            executar={executar}
          />
          {carga.automacao.lote !== null && (
            <UltimoLote
              lote={carga.automacao.lote}
              api={api}
              ocupado={ocupado}
              executar={executar}
            />
          )}
          <AprovarTudo propostas={esperando} api={api} ocupado={ocupado} executar={executar} />
        </>
      )}

      {carga.fase === "pronta" &&
        esperando.length === 0 &&
        contarResultados(tentativas) === 0 &&
        !criando && (
          <section className="aviso">
            <h2>Nada esperando você</h2>
            <p>
              O que o ChatGPT ou o Claude propuserem aparece aqui para você aprovar. Também dá para
              criar um conceito em “+ Conceito”, no alto.
            </p>
          </section>
        )}

      {carga.fase === "pronta" && (
        <Resultados
          tentativas={tentativas}
          conceitos={carga.conceitos}
          api={api}
          ocupado={ocupado}
          executar={executar}
        />
      )}

      {esperando.map((proposta) => (
        <GrupoDoConceito
          key={proposta.conceito_id}
          proposta={proposta}
          api={api}
          ocupado={ocupado}
          executar={executar}
        />
      ))}

      {retidas.length > 0 && (
        <details className="de-fora">
          <summary>
            Ficaram de fora (
            {contar(
              retidas.reduce((total, proposta) => total + proposta.cards.length, 0),
              "card",
              "cards",
            )}
            )
          </summary>
          <p className="dica">
            A aprovação automática não deixou entrar. Nada aqui espera você: pode ignorar.
          </p>
          {retidas.map((proposta) => (
            <GrupoDoConceito
              key={proposta.conceito_id}
              proposta={proposta}
              api={api}
              ocupado={ocupado}
              executar={executar}
            />
          ))}
        </details>
      )}

      {entraram.length > 0 && (
        <EntrouSozinho entraram={entraram} api={api} ocupado={ocupado} executar={executar} />
      )}

      {suspensos.length > 0 && (
        <ForaDaRevisao suspensos={suspensos} api={api} ocupado={ocupado} executar={executar} />
      )}

      {carga.fase === "pronta" && (
        <SecaoDoArquivo
          arquivo={{
            em_uso: carga.arquivo.em_uso.filter((a) => doEspaco(a.area)),
            arquivadas: carga.arquivo.arquivadas.filter((a) => doEspaco(a.area)),
          }}
          api={api}
          ocupado={ocupado}
          executar={executar}
        />
      )}
    </main>
  );
}

interface PropsDoGrupo {
  proposta: PropostasDoConceito;
  api: ApiDeAprovacao;
  ocupado: boolean;
  executar: Executar;
}

function GrupoDoConceito({ proposta, api, ocupado, executar }: PropsDoGrupo) {
  const [editando, setEditando] = useState(false);
  const [confirmandoDescarte, setConfirmandoDescarte] = useState(false);
  const { conceito_id: id, nome, area, nivel, cards } = proposta;
  const proposto = proposta.situacao === "proposto";
  const quantos = cards.length;
  const idDoTitulo = `conceito-${id}`;

  return (
    <section className="grupo" aria-labelledby={idDoTitulo}>
      {editando ? (
        <FormularioDeConceito
          nome={nome}
          area={area}
          nivel={nivel}
          ocupado={ocupado}
          aoSalvar={async (novoNome, novaArea, novoNivel) => {
            if (await executar(() => api.editarConceito(id, novoNome, novaArea, novoNivel))) {
              setEditando(false);
            }
          }}
          aoCancelar={() => {
            setEditando(false);
          }}
        />
      ) : (
        <header className="cabeca-do-grupo">
          <h2 id={idDoTitulo}>{nome}</h2>
          {area !== null && <span className="area">{area}</span>}
          {nivel !== null && <span className="area">{NIVEIS[nivel]}</span>}
          <span className={proposto ? "selo" : "selo selo-neutro"}>
            {proposto ? "conceito proposto" : "conceito já aprovado"}
          </span>
        </header>
      )}

      {proposto && !editando && !confirmandoDescarte && (
        <div className="acoes">
          <button
            type="button"
            className="principal"
            disabled={ocupado}
            onClick={() => void executar(() => api.aprovarConceitoComCards(id))}
          >
            {quantos === 0
              ? "Aprovar conceito"
              : `Aprovar tudo (${contar(quantos, "card", "cards")})`}
          </button>
          {quantos > 0 && (
            <button
              type="button"
              disabled={ocupado}
              onClick={() => void executar(() => api.aprovarConceito(id))}
            >
              Aprovar só o conceito
            </button>
          )}
          <button
            type="button"
            disabled={ocupado}
            onClick={() => {
              setEditando(true);
            }}
          >
            Editar conceito
          </button>
          <button
            type="button"
            className="perigo"
            disabled={ocupado}
            onClick={() => {
              setConfirmandoDescarte(true);
            }}
          >
            Descartar conceito
          </button>
        </div>
      )}

      {confirmandoDescarte && (
        <div className="confirmacao">
          <p>
            Descartar “{nome}”
            {quantos > 0 &&
              ` e ${quantos === 1 ? "o card proposto" : `os ${String(quantos)} cards propostos`} dele`}
            ? Não dá para desfazer.
          </p>
          <div className="acoes">
            <button
              type="button"
              className="perigo"
              disabled={ocupado}
              onClick={() => void executar(() => api.descartarConceito(id))}
            >
              Sim, descartar
            </button>
            <button
              type="button"
              onClick={() => {
                setConfirmandoDescarte(false);
              }}
            >
              Cancelar
            </button>
          </div>
        </div>
      )}

      {!proposto && quantos > 1 && (
        <div className="acoes">
          <button
            type="button"
            className="principal"
            disabled={ocupado}
            onClick={() => void executar(() => api.aprovarConceitoComCards(id))}
          >
            Aprovar os {quantos} cards
          </button>
        </div>
      )}

      {quantos > 0 && (
        <ul className="cards-propostos">
          {cards.map((card) => (
            <li key={card.id}>
              <CardProposto
                card={card}
                conceitoAprovado={!proposto}
                api={api}
                ocupado={ocupado}
                executar={executar}
              />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

interface PropsDoCard {
  card: CardDaProposta;
  conceitoAprovado: boolean;
  api: ApiDeAprovacao;
  ocupado: boolean;
  executar: Executar;
}

function CardProposto({ card, conceitoAprovado, api, ocupado, executar }: PropsDoCard) {
  const [editando, setEditando] = useState(false);

  if (editando) {
    return (
      <FormularioDeCard
        tipo={card.tipo}
        frente={card.frente}
        verso={card.verso}
        detalhes={card.detalhes}
        ocupado={ocupado}
        aoSalvar={async (frente, verso, detalhes) => {
          if (await executar(() => api.editarCard(card.id, frente, verso, detalhes))) {
            setEditando(false);
          }
        }}
        aoCancelar={() => {
          setEditando(false);
        }}
      />
    );
  }

  return (
    <article className="card-proposto" aria-label={`Card: ${card.frente}`}>
      <CardLegivel
        tipo={card.tipo}
        frente={card.frente}
        verso={card.verso}
        detalhes={card.detalhes}
      />
      {card.retido_por != null && <p className="retido">Ficou aqui: {card.retido_por}</p>}
      {card.aguarda_conferencia && (
        <p className="dica">Esperando a conferência do Claude. Se quiser, decida você.</p>
      )}
      <div className="acoes">
        {conceitoAprovado && (
          <button
            type="button"
            className="principal"
            disabled={ocupado}
            onClick={() => void executar(() => api.aprovarCard(card.id))}
          >
            Aprovar card
          </button>
        )}
        <button
          type="button"
          disabled={ocupado}
          onClick={() => {
            setEditando(true);
          }}
        >
          Editar card
        </button>
        <button
          type="button"
          className="perigo"
          disabled={ocupado}
          onClick={() => void executar(() => api.descartarCard(card.id))}
        >
          Descartar card
        </button>
      </div>
    </article>
  );
}

interface PropsDosSuspensos {
  suspensos: CardSuspenso[];
  api: ApiDeAprovacao;
  ocupado: boolean;
  executar: Executar;
}

/** Os cards que o Rafael marcou como errados: corrigir ou só trazer de volta (ADR 0031). */
function ForaDaRevisao({ suspensos, api, ocupado, executar }: PropsDosSuspensos) {
  return (
    <section className="grupo" aria-labelledby="fora-da-revisao">
      <header className="cabeca-do-grupo">
        <h2 id="fora-da-revisao">Fora da revisão</h2>
        <span className="area">{contar(suspensos.length, "card", "cards")}</span>
      </header>
      <ul className="cards-propostos">
        {suspensos.map((card) => (
          <li key={card.card_id}>
            <CardSuspensoNaLista card={card} api={api} ocupado={ocupado} executar={executar} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function CardSuspensoNaLista({
  card,
  api,
  ocupado,
  executar,
}: {
  card: CardSuspenso;
  api: ApiDeAprovacao;
  ocupado: boolean;
  executar: Executar;
}) {
  const [corrigindo, setCorrigindo] = useState(false);

  if (corrigindo) {
    return (
      <FormularioDeCorrecao
        card={card}
        ocupado={ocupado}
        aoSalvar={async (frente, verso, tratarComoNovo, detalhes) => {
          const deuCerto = await executar(async () => {
            await api.corrigirCard(card.card_id, frente, verso, tratarComoNovo, detalhes);
            await api.reativarCard(card.card_id);
          });
          if (deuCerto) setCorrigindo(false);
        }}
        aoCancelar={() => {
          setCorrigindo(false);
        }}
      />
    );
  }

  return (
    <article className="card-proposto" aria-label={`Fora da revisão: ${card.frente}`}>
      <p className="area">{card.conceito}</p>
      <CardLegivel
        tipo={card.tipo}
        frente={card.frente}
        verso={card.verso}
        detalhes={card.detalhes}
      />
      <div className="acoes">
        <button
          type="button"
          className="principal"
          disabled={ocupado}
          onClick={() => {
            setCorrigindo(true);
          }}
        >
          Corrigir
        </button>
        <button
          type="button"
          disabled={ocupado}
          onClick={() => void executar(() => api.reativarCard(card.card_id))}
        >
          Voltar sem mudar
        </button>
      </div>
    </article>
  );
}

function FormularioDeCorrecao({
  card,
  ocupado,
  aoSalvar,
  aoCancelar,
}: {
  card: CardSuspenso;
  ocupado: boolean;
  aoSalvar: (
    frente: string,
    verso: string,
    tratarComoNovo: boolean,
    detalhes: DetalhesDoCard | undefined,
  ) => Promise<void>;
  aoCancelar: () => void;
}) {
  const [frente, setFrente] = useState(card.frente);
  const [verso, setVerso] = useState(card.verso);
  const [rascunho, setRascunho] = useState(() => rascunhoDe(card.detalhes));
  const [aviso, setAviso] = useState<string | null>(null);
  const [tratarComoNovo, setTratarComoNovo] = useState(false);
  const rotulos = ROTULOS_DO_TIPO[card.tipo];

  function salvar() {
    const montagem = montarDetalhes(card.tipo, rascunho);
    if (!montagem.ok) {
      setAviso(montagem.erro);
      return;
    }
    setAviso(null);
    void aoSalvar(frente, verso, tratarComoNovo, montagem.detalhes);
  }

  return (
    <form className="formulario" aria-label="Corrigir card" onSubmit={aoEnviarFormulario(salvar)}>
      <label>
        {rotulos.frente}
        <textarea
          value={frente}
          required
          rows={2}
          onChange={(e) => {
            setFrente(e.target.value);
          }}
        />
      </label>
      <label>
        {rotulos.verso}
        <textarea
          value={verso}
          required
          rows={3}
          onChange={(e) => {
            setVerso(e.target.value);
          }}
        />
      </label>
      <CamposDoTipo tipo={card.tipo} valor={rascunho} aoMudar={setRascunho} />
      {aviso !== null && (
        <p role="alert" className="erro">
          {aviso}
        </p>
      )}
      <label className="marcar">
        <input
          type="checkbox"
          checked={tratarComoNovo}
          onChange={(e) => {
            setTratarComoNovo(e.target.checked);
          }}
        />
        Mudou muito: estudar como card novo
      </label>
      <BotoesDoFormulario rotulo="Salvar e voltar" ocupado={ocupado} aoCancelar={aoCancelar} />
    </form>
  );
}

function aoEnviarFormulario(acao: () => void) {
  return (evento: SyntheticEvent) => {
    evento.preventDefault();
    acao();
  };
}

function SeletorDeNivel({
  valor,
  aoMudar,
}: {
  valor: NivelDoConceito | null;
  aoMudar: (nivel: NivelDoConceito | null) => void;
}) {
  return (
    <label>
      Nível (opcional)
      <select
        value={valor ?? ""}
        onChange={(e) => {
          aoMudar(lerNivel(e.target.value));
        }}
      >
        <option value="">Não definido</option>
        {Object.entries(NIVEIS).map(([nivel, rotulo]) => (
          <option key={nivel} value={nivel}>
            {rotulo}
          </option>
        ))}
      </select>
    </label>
  );
}

interface PropsDoFormularioDeConceito {
  nome: string;
  area: string | null;
  nivel: NivelDoConceito | null;
  ocupado: boolean;
  aoSalvar: (nome: string, area: string | null, nivel: NivelDoConceito | null) => Promise<void>;
  aoCancelar: () => void;
}

function FormularioDeConceito(props: PropsDoFormularioDeConceito) {
  const [nome, setNome] = useState(props.nome);
  const [area, setArea] = useState(props.area ?? "");
  const [nivel, setNivel] = useState(props.nivel);

  return (
    <form
      className="formulario"
      aria-label="Editar conceito"
      onSubmit={aoEnviarFormulario(() => void props.aoSalvar(nome, area.trim() || null, nivel))}
    >
      <label>
        Nome do conceito
        <input
          value={nome}
          required
          onChange={(e) => {
            setNome(e.target.value);
          }}
        />
      </label>
      <label>
        Área (opcional)
        <input
          value={area}
          onChange={(e) => {
            setArea(e.target.value);
          }}
        />
      </label>
      <SeletorDeNivel valor={nivel} aoMudar={setNivel} />
      <BotoesDoFormulario rotulo="Salvar" ocupado={props.ocupado} aoCancelar={props.aoCancelar} />
    </form>
  );
}

interface PropsDoFormularioDeCard {
  tipo: TipoDeCard;
  frente: string;
  verso: string;
  detalhes: DetalhesDoCard | undefined;
  ocupado: boolean;
  aoSalvar: (frente: string, verso: string, detalhes: DetalhesDoCard | undefined) => Promise<void>;
  aoCancelar: () => void;
}

function FormularioDeCard(props: PropsDoFormularioDeCard) {
  const [frente, setFrente] = useState(props.frente);
  const [verso, setVerso] = useState(props.verso);
  const [rascunho, setRascunho] = useState(() => rascunhoDe(props.detalhes));
  const [aviso, setAviso] = useState<string | null>(null);
  const rotulos = ROTULOS_DO_TIPO[props.tipo];

  function salvar() {
    const montagem = montarDetalhes(props.tipo, rascunho);
    if (!montagem.ok) {
      setAviso(montagem.erro);
      return;
    }
    setAviso(null);
    void props.aoSalvar(frente, verso, montagem.detalhes);
  }

  return (
    <form className="formulario" aria-label="Editar card" onSubmit={aoEnviarFormulario(salvar)}>
      <label>
        {rotulos.frente}
        <textarea
          value={frente}
          required
          rows={2}
          onChange={(e) => {
            setFrente(e.target.value);
          }}
        />
      </label>
      <label>
        {rotulos.verso}
        <textarea
          value={verso}
          required
          rows={3}
          onChange={(e) => {
            setVerso(e.target.value);
          }}
        />
      </label>
      <CamposDoTipo tipo={props.tipo} valor={rascunho} aoMudar={setRascunho} />
      {aviso !== null && (
        <p role="alert" className="erro">
          {aviso}
        </p>
      )}
      <BotoesDoFormulario rotulo="Salvar" ocupado={props.ocupado} aoCancelar={props.aoCancelar} />
    </form>
  );
}

interface PropsDoFormularioDeProposta {
  areaSugerida: string;
  ocupado: boolean;
  aoEnviar: (proposta: PropostaNova) => Promise<void>;
  aoCancelar: () => void;
}

function FormularioDeProposta({
  areaSugerida,
  ocupado,
  aoEnviar,
  aoCancelar,
}: PropsDoFormularioDeProposta) {
  const [nome, setNome] = useState("");
  const [area, setArea] = useState(areaSugerida);
  const [nivel, setNivel] = useState<NivelDoConceito | null>(null);
  const [linhas, setLinhas] = useState<LinhaDeCard[]>([{ chave: 0, frente: "", verso: "" }]);
  const [aviso, setAviso] = useState<string | null>(null);

  function mudarLinha(chave: number, campo: "frente" | "verso", valor: string) {
    setLinhas((atuais) =>
      atuais.map((linha) => (linha.chave === chave ? { ...linha, [campo]: valor } : linha)),
    );
  }

  function enviar() {
    const montagem = montarProposta(nome, area, linhas, nivel);
    if (!montagem.ok) {
      setAviso(montagem.erro);
      return;
    }
    setAviso(null);
    void aoEnviar(montagem.proposta);
  }

  return (
    <form
      className="formulario grupo"
      aria-label="Novo conceito"
      onSubmit={aoEnviarFormulario(enviar)}
    >
      <h2>Novo conceito</h2>
      <p className="dica">Tudo nasce proposto: depois é só aprovar aqui embaixo.</p>
      <label>
        Nome do conceito
        <input
          value={nome}
          onChange={(e) => {
            setNome(e.target.value);
          }}
        />
      </label>
      <label>
        Área (opcional)
        <input
          value={area}
          onChange={(e) => {
            setArea(e.target.value);
          }}
        />
      </label>
      <SeletorDeNivel valor={nivel} aoMudar={setNivel} />

      {linhas.map((linha, indice) => (
        <fieldset key={linha.chave} className="linha-de-card">
          <legend>Card {indice + 1}</legend>
          <label>
            Frente do card {indice + 1}
            <textarea
              value={linha.frente}
              rows={2}
              onChange={(e) => {
                mudarLinha(linha.chave, "frente", e.target.value);
              }}
            />
          </label>
          <label>
            Verso do card {indice + 1}
            <textarea
              value={linha.verso}
              rows={2}
              onChange={(e) => {
                mudarLinha(linha.chave, "verso", e.target.value);
              }}
            />
          </label>
          {linhas.length > 1 && (
            <button
              type="button"
              className="perigo"
              onClick={() => {
                setLinhas((atuais) => atuais.filter((outra) => outra.chave !== linha.chave));
              }}
            >
              Remover card {indice + 1}
            </button>
          )}
        </fieldset>
      ))}

      <button
        type="button"
        onClick={() => {
          setLinhas((atuais) => [
            ...atuais,
            { chave: Math.max(...atuais.map((l) => l.chave)) + 1, frente: "", verso: "" },
          ]);
        }}
      >
        + Adicionar card
      </button>

      {aviso !== null && (
        <p role="alert" className="erro">
          {aviso}
        </p>
      )}
      <BotoesDoFormulario rotulo="Criar proposta" ocupado={ocupado} aoCancelar={aoCancelar} />
    </form>
  );
}

function BotoesDoFormulario({
  rotulo,
  ocupado,
  aoCancelar,
}: {
  rotulo: string;
  ocupado: boolean;
  aoCancelar: () => void;
}) {
  return (
    <div className="acoes">
      <button type="submit" className="principal" disabled={ocupado}>
        {rotulo}
      </button>
      <button type="button" onClick={aoCancelar}>
        Cancelar
      </button>
    </div>
  );
}
