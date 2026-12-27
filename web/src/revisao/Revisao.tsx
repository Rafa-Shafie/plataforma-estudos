import { useCallback, useEffect, useReducer, useRef, useState, type ReactNode } from "react";

import { mensagemDe, type ApiDeRevisao, type Confianca, type Nota } from "../api/cliente";
import { alternativasDe, embaralhar } from "../cards/detalhes";
import { Icone } from "../Icones";
import { contar } from "../texto";
import { jaPulou, lembrarQuePulou } from "./aquecimento";
import { descreverEspera, estadoInicial, reduzir, type CardNaFila, type Novos } from "./fila";
import { formatarIntervalo } from "./previa";

const NOTAS: readonly { nota: Nota; rotulo: string; tecla: string }[] = [
  { nota: "errei", rotulo: "Errei", tecla: "1" },
  { nota: "dificil", rotulo: "Difícil", tecla: "2" },
  { nota: "bom", rotulo: "Bom", tecla: "3" },
  { nota: "facil", rotulo: "Fácil", tecla: "4" },
];

// Marcada antes de revelar (ADR 0037). Marcar não revela: dá para trocar ou desmarcar até pedir
// "Mostrar resposta". Sem marca, a revisão fica sem confiança.
const CONFIANCAS: readonly { confianca: Confianca; rotulo: string; tecla: string }[] = [
  { confianca: "chutando", rotulo: "Chutando", tecla: "Q" },
  { confianca: "talvez", rotulo: "Talvez", tecla: "W" },
  { confianca: "seguro", rotulo: "Seguro", tecla: "E" },
  { confianca: "certeza", rotulo: "Certeza", tecla: "R" },
];

/** A última resposta dada, enquanto dá para desfazê-la (ADR 0032). */
interface Ultima {
  revisaoId: string;
  card: CardNaFila;
  nota: Nota;
}

const MOTIVOS = {
  nao_testado: "ainda não testado",
  errou: "você errou na última vez",
} as const;

const relogioDoNavegador = (): Date => new Date();
const UMA_HORA = 60 * 60_000;

interface Props {
  api: ApiDeRevisao;
  relogio?: () => Date;
  /** O espaço da sessão (ADR 0064). Trocou o espaço, a tela recomeça: dê-lhe outra `key`. */
  espacoId?: string;
  seletor?: ReactNode;
  /** A fila acabou: o que espera em cada espaço mudou. */
  aoAcabar?: () => void;
}

/** A revisão do dia: frente, verso, nota; quando a fila acaba, pergunta de novo ao servidor. */
export function Revisao({ api, relogio = relogioDoNavegador, espacoId, seletor, aoAcabar }: Props) {
  const [estado, despachar] = useReducer(reduzir, estadoInicial);
  const recarregar = useCallback(() => {
    despachar({ tipo: "recarregar" });
  }, []);
  // Ligado quando ele pede para passar da meta de cards novos; vale só enquanto a tela está aberta.
  const [continuando, setContinuando] = useState(false);
  const continuar = useCallback(() => {
    setContinuando(true);
    despachar({ tipo: "recarregar" });
  }, []);
  const parar = useCallback(() => {
    setContinuando(false);
    despachar({ tipo: "parar" });
  }, []);

  const diaDaSessao = useRef("");
  const pularAquecimento = useCallback(() => {
    lembrarQuePulou(diaDaSessao.current, espacoId);
    despachar({ tipo: "pular-aquecimento" });
  }, [espacoId]);

  useEffect(() => {
    if (estado.fase !== "carregando") return;
    let ignorar = false;
    api.buscarSessao(continuando, espacoId).then(
      (sessao) => {
        if (ignorar) return;
        // Pulado uma vez, o aquecimento não volta no mesmo dia de estudo.
        const semPulado = jaPulou(sessao.dia_de_estudo, espacoId)
          ? { ...sessao, aquecimento: [] }
          : sessao;
        diaDaSessao.current = sessao.dia_de_estudo;
        despachar({ tipo: "sessao-carregada", sessao: semPulado });
      },
      (erro: unknown) => {
        if (!ignorar) despachar({ tipo: "falhou-ao-carregar", mensagem: mensagemDe(erro) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, estado.fase, continuando, espacoId]);

  const acabou = estado.feitos > 0 && (estado.fase === "fim" || estado.fase === "aguardando");
  useEffect(() => {
    if (acabou) aoAcabar?.();
  }, [acabou, aoAcabar]);

  const [ultima, setUltima] = useState<Ultima | null>(null);
  const [erroAoDesfazer, setErroAoDesfazer] = useState<string | null>(null);

  const card = estado.fase === "revisando" ? estado.fila[0] : undefined;
  const revelado = estado.fase === "revisando" && estado.revelado;
  const confianca = estado.fase === "revisando" ? estado.confianca : null;
  const enviando = estado.fase === "revisando" && estado.enviando;

  // Trava contra clique duplo: a nota não pode ser gravada duas vezes para o mesmo card.
  const emEnvio = useRef(false);
  const responder = useCallback(
    (nota: Nota) => {
      if (card === undefined || !revelado || emEnvio.current) return;
      emEnvio.current = true;
      despachar({ tipo: "enviando" });
      api.responder(card.card_id, nota, confianca ?? undefined, card.doAquecimento).then(
        (resposta) => {
          emEnvio.current = false;
          setErroAoDesfazer(null);
          setUltima({ revisaoId: resposta.revisao_id, card, nota });
          despachar({ tipo: "respondido", nota });
        },
        (erro: unknown) => {
          emEnvio.current = false;
          despachar({ tipo: "falhou-ao-responder", mensagem: mensagemDe(erro) });
        },
      );
    },
    [api, card, revelado, confianca],
  );

  const suspender = useCallback(() => {
    if (card === undefined || !revelado || emEnvio.current) return;
    emEnvio.current = true;
    despachar({ tipo: "enviando" });
    api.suspenderCard(card.card_id).then(
      () => {
        emEnvio.current = false;
        despachar({ tipo: "suspenso" });
      },
      (erro: unknown) => {
        emEnvio.current = false;
        despachar({ tipo: "falhou-ao-responder", mensagem: mensagemDe(erro) });
      },
    );
  }, [api, card, revelado]);

  const tirarAssunto = useCallback(() => {
    if (card === undefined || emEnvio.current) return;
    emEnvio.current = true;
    const conceitoId = card.conceito_id;
    api.suspenderConceito(conceitoId).then(
      () => {
        emEnvio.current = false;
        // Desfazer uma resposta deste assunto não valeria mais: o card saiu da revisão.
        setUltima((antes) => (antes?.card.conceito_id === conceitoId ? null : antes));
        despachar({ tipo: "assunto-retirado", conceitoId });
      },
      (erro: unknown) => {
        emEnvio.current = false;
        despachar({ tipo: "falhou-ao-responder", mensagem: mensagemDe(erro) });
      },
    );
  }, [api, card]);

  const desfazer = useCallback(() => {
    if (ultima === null || emEnvio.current) return;
    emEnvio.current = true;
    api.desfazerResposta(ultima.revisaoId).then(
      () => {
        emEnvio.current = false;
        setUltima(null);
        setErroAoDesfazer(null);
        despachar({ tipo: "desfeito", card: ultima.card });
      },
      (erro: unknown) => {
        emEnvio.current = false;
        // Se a API recusou, tentar de novo não adianta: a resposta fica como está.
        setUltima(null);
        setErroAoDesfazer(mensagemDe(erro));
      },
    );
  }, [api, ultima]);

  useEffect(() => {
    function aoTeclarParaDesfazer(evento: KeyboardEvent) {
      if (evento.repeat || evento.altKey || evento.ctrlKey || evento.metaKey) return;
      if (evento.key.toLowerCase() !== "z" || ultima === null) return;
      const foco =
        evento.target instanceof HTMLElement
          ? evento.target.closest("button, input, textarea")
          : null;
      if (foco !== null) return;
      evento.preventDefault();
      desfazer();
    }
    window.addEventListener("keydown", aoTeclarParaDesfazer);
    return () => {
      window.removeEventListener("keydown", aoTeclarParaDesfazer);
    };
  }, [ultima, desfazer]);

  useEffect(() => {
    if (card === undefined) return;
    function aoTeclar(evento: KeyboardEvent) {
      if (evento.repeat || evento.altKey || evento.ctrlKey || evento.metaKey) return;
      const pedeResposta = evento.key === " " || evento.key === "Enter";
      const foco =
        evento.target instanceof HTMLElement
          ? evento.target.closest("button, input, textarea")
          : null;
      // Num botão ou campo com foco, a tecla é dele. Menos num grau de confiança: lá as letras
      // continuam valendo, e no grau já marcado o espaço mostra a resposta em vez de desmarcar.
      const noGrau = foco?.classList.contains("grau") ?? false;
      const marcadoEmFoco = foco?.getAttribute("aria-pressed") === "true";
      if (foco !== null && !(noGrau && (!pedeResposta || marcadoEmFoco))) return;
      if (!revelado && pedeResposta) {
        evento.preventDefault();
        despachar({ tipo: "revelar" });
        return;
      }
      const marcada = CONFIANCAS.find(({ tecla }) => tecla === evento.key.toUpperCase());
      if (!revelado && marcada !== undefined) {
        evento.preventDefault();
        despachar({ tipo: "marcar", confianca: marcada.confianca });
        return;
      }
      const escolhida = NOTAS.find(({ tecla }) => tecla === evento.key);
      if (revelado && escolhida !== undefined) {
        evento.preventDefault();
        responder(escolhida.nota);
      }
    }
    window.addEventListener("keydown", aoTeclar);
    return () => {
      window.removeEventListener("keydown", aoTeclar);
    };
  }, [card, revelado, responder]);

  return (
    <main className="revisao">
      <header className="topo">
        <div className="titulo">
          <h1>Revisão</h1>
          <p className="placar" aria-live="polite">
            {estado.fase === "revisando"
              ? `${contar(estado.feitos, "feito", "feitos")} · ${String(estado.fila.length)} na fila`
              : contar(estado.feitos, "feito", "feitos")}
          </p>
        </div>
        <a href="#/lembrete" className="botao-icone" aria-label="Lembrete">
          <Icone nome="sino" />
        </a>
      </header>
      {seletor}
      <aside className="atalhos" aria-label="Atalhos">
        <h2>Atalhos</h2>
        <ul>
          <li>
            Mostrar resposta <kbd>espaço</kbd>
          </li>
          <li>
            Notas <kbd>1–4</kbd>
          </li>
          <li>
            Confiança <kbd>Q–R</kbd>
          </li>
          <li>
            Desfazer <kbd>Z</kbd>
          </li>
        </ul>
      </aside>

      {ultima !== null && (
        <div className={`desfazer nota-${ultima.nota}`} role="status">
          <p>
            Você respondeu <strong>{NOTAS.find((n) => n.nota === ultima.nota)?.rotulo}</strong>. O
            card volta em {formatarIntervalo(ultima.card.previa[ultima.nota])}.
          </p>
          <button type="button" aria-keyshortcuts="Z" onClick={desfazer}>
            Desfazer<kbd>Z</kbd>
          </button>
        </div>
      )}
      {erroAoDesfazer !== null && (
        <p role="alert" className="erro">
          Não deu para desfazer: {erroAoDesfazer}
        </p>
      )}

      {estado.fase === "carregando" && <p role="status">Carregando…</p>}

      {estado.fase === "falha" && (
        <section className="aviso">
          <p role="alert">{estado.mensagem}</p>
          <button type="button" onClick={recarregar}>
            Tentar de novo
          </button>
        </section>
      )}

      {estado.fase === "revisando" && continuando && (
        <div className="alem-da-meta">
          <p>{descreverNovos(estado.novos)}</p>
          <button type="button" disabled={enviando} onClick={parar}>
            Parar de ver novos
          </button>
        </div>
      )}

      {estado.fase === "fim" && (
        <section className="aviso">
          <img className="fim-do-dia" src="/passaro.svg" alt="" />
          <h2>Terminou por hoje</h2>
          <p>
            {estado.feitos === 0
              ? "Nenhum card para revisar agora."
              : `Você revisou ${contar(estado.feitos, "card", "cards")} nesta sessão.`}
          </p>
          <ContinuarComNovos novos={estado.novos} aoContinuar={continuar} />
          <button type="button" className="secundario" onClick={recarregar}>
            Verificar de novo
          </button>
        </section>
      )}

      {estado.fase === "aguardando" && (
        <Aguardando
          quantos={estado.quantos}
          proximo={estado.proximo}
          relogio={relogio}
          aoVerificar={recarregar}
        >
          <ContinuarComNovos novos={estado.novos} aoContinuar={continuar} />
        </Aguardando>
      )}

      {card?.doAquecimento === true && estado.fase === "revisando" && (
        <div className="aquecimento">
          <p>
            <strong>Aquecimento</strong> ·{" "}
            {contar(
              estado.fila.filter((c) => c.doAquecimento).length,
              "card de pré-requisito",
              "cards de pré-requisitos",
            )}{" "}
            antes da revisão.
          </p>
          <button type="button" disabled={enviando} onClick={pularAquecimento}>
            Pular aquecimento
          </button>
        </div>
      )}

      {card !== undefined && (
        <CardDaVez
          key={card.card_id}
          card={card}
          dia={relogio().toDateString()}
          revelado={revelado}
          confianca={confianca}
          enviando={enviando}
          erro={estado.fase === "revisando" ? estado.erro : null}
          aoMarcar={(marcada) => {
            despachar({ tipo: "marcar", confianca: marcada });
          }}
          aoRevelar={() => {
            despachar({ tipo: "revelar" });
          }}
          aoResponder={responder}
          aoSuspender={suspender}
          aoTirarAssunto={tirarAssunto}
        />
      )}
    </main>
  );
}

function descreverNovos({ hoje, meta }: Novos): string {
  return `Cards novos hoje: ${String(hoje)} (meta: ${String(meta)}).`;
}

/** Quanto da meta já foi e, sobrando card novo, o convite para continuar (ADR 0048). */
function ContinuarComNovos({ novos, aoContinuar }: { novos: Novos; aoContinuar: () => void }) {
  return (
    <>
      {(novos.hoje > 0 || novos.haMais) && <p>{descreverNovos(novos)}</p>}
      {novos.haMais && (
        <button type="button" onClick={aoContinuar}>
          Continuar com cards novos
        </button>
      )}
    </>
  );
}

interface PropsDoCard {
  card: CardNaFila;
  /** Muda a ordem das alternativas de um dia para o outro. */
  dia: string;
  revelado: boolean;
  confianca: Confianca | null;
  enviando: boolean;
  erro: string | null;
  aoMarcar: (confianca: Confianca) => void;
  aoRevelar: () => void;
  aoResponder: (nota: Nota) => void;
  aoSuspender: () => void;
  aoTirarAssunto: () => void;
}

function CardDaVez(props: PropsDoCard) {
  const { card, revelado, confianca, enviando, erro } = props;
  const { aoMarcar, aoRevelar, aoResponder, aoSuspender, aoTirarAssunto } = props;
  const [confirmando, setConfirmando] = useState(false);
  const [confirmandoAssunto, setConfirmandoAssunto] = useState(false);
  const alternativas = alternativasDe(card.detalhes);
  const [ordem] = useState(() => embaralhar(alternativas.length, `${card.card_id}|${props.dia}`));
  // A posição (na ordem escrita) da alternativa tocada; vazio se ele só pediu a resposta.
  const [escolhida, setEscolhida] = useState<number | null>(null);
  const eMultipla = card.tipo === "multipla_escolha";
  const acertou = escolhida !== null && escolhida === card.detalhes?.correta;
  // Só uma sugestão: quem escolhe a nota é o Rafael.
  const sugerida: Nota | null = eMultipla && revelado && !acertou ? "errei" : null;

  return (
    <section className="card" aria-label="Card">
      {card.e_novo && <span className="selo">novo</span>}
      {card.tipo === "termo" && (
        <p className="pedido-de-explicacao">Explique com as suas palavras:</p>
      )}
      <p className="nome-do-conceito">{card.conceito}</p>
      {card.atencao !== undefined && card.atencao.length > 0 && (
        <p className="trava-leve">
          Antes deste assunto:{" "}
          {card.atencao.map((a, i) => (
            <span key={a.conceito_id}>
              {i > 0 && ", "}
              <strong>{a.nome}</strong> ({MOTIVOS[a.motivo]})
            </span>
          ))}
          .
        </p>
      )}
      <p className="frente">{card.frente}</p>
      {eMultipla && (
        <ol className="alternativas" aria-label="Alternativas">
          {ordem.map((posicao, lugar) => {
            const certa = revelado && posicao === card.detalhes?.correta;
            const suaErrada = revelado && posicao === escolhida && !certa;
            return (
              <li key={posicao}>
                <button
                  type="button"
                  className={`alternativa${certa ? " alternativa-certa" : ""}${suaErrada ? " alternativa-errada" : ""}`}
                  disabled={revelado}
                  onClick={() => {
                    setEscolhida(posicao);
                    aoRevelar();
                  }}
                >
                  <span className="letra">{"ABCDE"[lugar]}</span>
                  <span className="texto">{alternativas[posicao]}</span>
                  {certa && <span className="marca-da-alternativa">certa</span>}
                  {suaErrada && <span className="marca-da-alternativa">a sua</span>}
                </button>
              </li>
            );
          })}
        </ol>
      )}
      {revelado && (
        <>
          <hr />
          {eMultipla && (
            <p className="resultado-da-escolha" role="status">
              {escolhida === null
                ? "Você não escolheu uma alternativa."
                : acertou
                  ? "Você acertou."
                  : "Você errou."}
            </p>
          )}
          {card.tipo === "termo" ? (
            <dl className="camadas">
              <dt>O que é</dt>
              <dd className="verso">{card.verso}</dd>
              <dt>Como funciona</dt>
              <dd>{card.detalhes?.como_funciona}</dd>
              <dt>Onde aparece</dt>
              <dd>{card.detalhes?.onde_aparece}</dd>
            </dl>
          ) : (
            <p className="verso">{card.verso}</p>
          )}
          {confianca !== null && (
            <p className="marca-de-confianca">
              Você marcou: {CONFIANCAS.find((c) => c.confianca === confianca)?.rotulo}
            </p>
          )}
        </>
      )}

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}

      {revelado ? (
        <div className="notas">
          {NOTAS.map(({ nota, rotulo, tecla }) => (
            <button
              key={nota}
              type="button"
              className={`nota nota-${nota}${sugerida === nota ? " nota-sugerida" : ""}`}
              disabled={enviando}
              aria-keyshortcuts={tecla}
              onClick={() => {
                aoResponder(nota);
              }}
            >
              {rotulo}
              <span className="previa">{formatarIntervalo(card.previa[nota])}</span>
              {sugerida === nota && <span className="sugestao">sugerido</span>}
              <kbd>{tecla}</kbd>
            </button>
          ))}
        </div>
      ) : (
        <>
          <div className="confianca" role="group" aria-label="Quanto você confia que sabe?">
            <p className="confianca-pergunta">Quanto você confia que sabe? (opcional)</p>
            <div className="graus">
              {CONFIANCAS.map(({ confianca: grau, rotulo, tecla }) => (
                <button
                  key={grau}
                  type="button"
                  className={`grau grau-${grau}`}
                  aria-keyshortcuts={tecla}
                  aria-pressed={confianca === grau}
                  onClick={() => {
                    aoMarcar(grau);
                  }}
                >
                  {rotulo}
                  <kbd>{tecla}</kbd>
                </button>
              ))}
            </div>
          </div>
          <button type="button" className="revelar" aria-keyshortcuts="Space" onClick={aoRevelar}>
            Mostrar resposta
            <kbd>espaço</kbd>
          </button>
        </>
      )}

      {revelado && !confirmando && (
        <button
          type="button"
          className="esta-errado"
          disabled={enviando}
          onClick={() => {
            setConfirmando(true);
          }}
        >
          Está errado
        </button>
      )}
      {revelado && confirmando && (
        <div className="confirmacao">
          <p>
            Tirar este card da revisão? Ele não é apagado: dá para corrigir e trazer de volta na aba
            Aprovar.
          </p>
          <div className="acoes">
            <button type="button" className="perigo" disabled={enviando} onClick={aoSuspender}>
              Sim, tirar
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
      )}

      {confirmandoAssunto ? (
        <div className="confirmacao">
          <p>
            Tirar “{card.conceito}” da revisão? Saem todos os cards deste assunto. Nada é apagado:
            dá para trazer de volta em Conceitos.
          </p>
          <div className="acoes">
            <button type="button" className="perigo" disabled={enviando} onClick={aoTirarAssunto}>
              Sim, tirar o assunto
            </button>
            <button
              type="button"
              onClick={() => {
                setConfirmandoAssunto(false);
              }}
            >
              Cancelar
            </button>
          </div>
        </div>
      ) : (
        <button
          type="button"
          className="esta-errado"
          disabled={enviando}
          onClick={() => {
            setConfirmandoAssunto(true);
          }}
        >
          Não quero este assunto
        </button>
      )}
    </section>
  );
}

interface PropsDaEspera {
  quantos: number;
  proximo: Date;
  relogio: () => Date;
  aoVerificar: () => void;
  children: ReactNode;
}

/** Cards errados voltam em minutos: espera e pergunta de novo na hora (ADR 0024). */
function Aguardando({ quantos, proximo, relogio, aoVerificar, children }: PropsDaEspera) {
  const [agora, setAgora] = useState(relogio);

  useEffect(() => {
    // Um segundo de folga para o servidor já considerar o card vencido. E, por garantia,
    // pergunta de novo pelo menos a cada hora.
    const falta = Math.max(0, proximo.getTime() - relogio().getTime());
    const espera = Math.min(falta + 1_000, UMA_HORA);
    const verificacao = window.setTimeout(aoVerificar, espera);
    const tique = window.setInterval(() => {
      setAgora(relogio());
    }, 15_000);
    return () => {
      window.clearTimeout(verificacao);
      window.clearInterval(tique);
    };
  }, [proximo, relogio, aoVerificar]);

  return (
    <section className="aviso">
      <h2>Quase lá</h2>
      <p role="status">{descreverEspera(quantos, proximo, agora)}</p>
      <p className="dica">Pode deixar esta tela aberta: o card aparece sozinho.</p>
      {children}
      <button type="button" className="secundario" onClick={aoVerificar}>
        Verificar agora
      </button>
    </section>
  );
}
