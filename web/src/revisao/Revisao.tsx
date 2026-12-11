import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import { mensagemDe, type ApiDeRevisao, type CardParaRevisar, type Nota } from "../api/cliente";
import { contar } from "../texto";
import { descreverEspera, estadoInicial, reduzir } from "./fila";

const NOTAS: readonly { nota: Nota; rotulo: string; tecla: string }[] = [
  { nota: "errei", rotulo: "Errei", tecla: "1" },
  { nota: "dificil", rotulo: "Difícil", tecla: "2" },
  { nota: "bom", rotulo: "Bom", tecla: "3" },
  { nota: "facil", rotulo: "Fácil", tecla: "4" },
];

const relogioDoNavegador = (): Date => new Date();
const UMA_HORA = 60 * 60_000;

interface Props {
  api: ApiDeRevisao;
  relogio?: () => Date;
}

/** A revisão do dia: frente, verso, nota; quando a fila acaba, pergunta de novo ao servidor. */
export function Revisao({ api, relogio = relogioDoNavegador }: Props) {
  const [estado, despachar] = useReducer(reduzir, estadoInicial);
  const recarregar = useCallback(() => {
    despachar({ tipo: "recarregar" });
  }, []);

  useEffect(() => {
    if (estado.fase !== "carregando") return;
    let ignorar = false;
    api.buscarSessao().then(
      (sessao) => {
        if (!ignorar) despachar({ tipo: "sessao-carregada", sessao });
      },
      (erro: unknown) => {
        if (!ignorar) despachar({ tipo: "falhou-ao-carregar", mensagem: mensagemDe(erro) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, estado.fase]);

  const card = estado.fase === "revisando" ? estado.fila[0] : undefined;
  const revelado = estado.fase === "revisando" && estado.revelado;
  const enviando = estado.fase === "revisando" && estado.enviando;

  // Trava contra clique duplo: a nota não pode ser gravada duas vezes para o mesmo card.
  const emEnvio = useRef(false);
  const responder = useCallback(
    (nota: Nota) => {
      if (card === undefined || !revelado || emEnvio.current) return;
      emEnvio.current = true;
      despachar({ tipo: "enviando" });
      api.responder(card.card_id, nota).then(
        () => {
          emEnvio.current = false;
          despachar({ tipo: "respondido" });
        },
        (erro: unknown) => {
          emEnvio.current = false;
          despachar({ tipo: "falhou-ao-responder", mensagem: mensagemDe(erro) });
        },
      );
    },
    [api, card, revelado],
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

  useEffect(() => {
    if (card === undefined) return;
    function aoTeclar(evento: KeyboardEvent) {
      if (evento.repeat || evento.altKey || evento.ctrlKey || evento.metaKey) return;
      // Num botão ou campo com foco, a tecla é dele.
      if (
        evento.target instanceof HTMLElement &&
        evento.target.closest("button, input, textarea")
      ) {
        return;
      }
      if (!revelado && (evento.key === " " || evento.key === "Enter")) {
        evento.preventDefault();
        despachar({ tipo: "revelar" });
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
        <h1>Revisão</h1>
        <p className="placar" aria-live="polite">
          {estado.fase === "revisando"
            ? `${contar(estado.feitos, "feito", "feitos")} · ${String(estado.fila.length)} na fila`
            : contar(estado.feitos, "feito", "feitos")}
        </p>
      </header>

      {estado.fase === "carregando" && <p role="status">Carregando…</p>}

      {estado.fase === "falha" && (
        <section className="aviso">
          <p role="alert">{estado.mensagem}</p>
          <button type="button" onClick={recarregar}>
            Tentar de novo
          </button>
        </section>
      )}

      {estado.fase === "fim" && (
        <section className="aviso">
          <h2>Terminou por hoje</h2>
          <p>
            {estado.feitos === 0
              ? "Nenhum card para revisar agora."
              : `Você revisou ${contar(estado.feitos, "card", "cards")} nesta sessão.`}
          </p>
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
        />
      )}

      {card !== undefined && (
        <CardDaVez
          key={card.card_id}
          card={card}
          revelado={revelado}
          enviando={enviando}
          erro={estado.fase === "revisando" ? estado.erro : null}
          aoRevelar={() => {
            despachar({ tipo: "revelar" });
          }}
          aoResponder={responder}
          aoSuspender={suspender}
        />
      )}
    </main>
  );
}

interface PropsDoCard {
  card: CardParaRevisar;
  revelado: boolean;
  enviando: boolean;
  erro: string | null;
  aoRevelar: () => void;
  aoResponder: (nota: Nota) => void;
  aoSuspender: () => void;
}

function CardDaVez(props: PropsDoCard) {
  const { card, revelado, enviando, erro, aoRevelar, aoResponder, aoSuspender } = props;
  const [confirmando, setConfirmando] = useState(false);

  return (
    <section className="card" aria-label="Card">
      {card.e_novo && <span className="selo">novo</span>}
      <p className="frente">{card.frente}</p>
      {revelado && (
        <>
          <hr />
          <p className="verso">{card.verso}</p>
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
              className={`nota nota-${nota}`}
              disabled={enviando}
              aria-keyshortcuts={tecla}
              onClick={() => {
                aoResponder(nota);
              }}
            >
              {rotulo}
              <kbd>{tecla}</kbd>
            </button>
          ))}
        </div>
      ) : (
        <button type="button" className="revelar" aria-keyshortcuts="Space" onClick={aoRevelar}>
          Mostrar resposta
          <kbd>espaço</kbd>
        </button>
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
    </section>
  );
}

interface PropsDaEspera {
  quantos: number;
  proximo: Date;
  relogio: () => Date;
  aoVerificar: () => void;
}

/** Cards errados voltam em minutos: espera e pergunta de novo na hora (ADR 0024). */
function Aguardando({ quantos, proximo, relogio, aoVerificar }: PropsDaEspera) {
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
      <button type="button" className="secundario" onClick={aoVerificar}>
        Verificar agora
      </button>
    </section>
  );
}
