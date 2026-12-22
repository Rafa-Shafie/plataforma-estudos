// A aprovação automática na aba Aprovar (ADR 0042): o interruptor, o que entrou sozinho e o
// "aprovar tudo". Nenhuma regra mora aqui: quem decide o que entra é o servidor.
import { useState } from "react";

import type {
  ApiDeAprovacao,
  Automacao,
  EntradaAutomatica,
  PropostasDoConceito,
} from "../api/cliente";
import { contar } from "../texto";
import type { Executar } from "./Aprovacao";

interface Props {
  api: ApiDeAprovacao;
  ocupado: boolean;
  executar: Executar;
}

export function Interruptor({
  ligada,
  conferencia,
  esperando,
  api,
  ocupado,
  executar,
}: Props & { ligada: boolean; conferencia: boolean; esperando: number }) {
  return (
    <section className="grupo" aria-label="Automação">
      <label className="interruptor">
        <input
          type="checkbox"
          role="switch"
          checked={ligada}
          disabled={ocupado}
          onChange={(e) => {
            const nova = e.target.checked;
            void executar(() => api.mudarAutomacao(nova));
          }}
        />
        Aprovação automática
      </label>
      <p className="dica">
        {ligada
          ? "O que o ChatGPT ou o Claude propuserem entra direto na revisão. O duvidoso e o parecido com o que já existe ficam em “Ficaram de fora”, sem esperar por você."
          : "Desligada: tudo o que a IA propõe espera a sua aprovação."}
      </p>
      {ligada && (
        <>
          <label className="interruptor">
            <input
              type="checkbox"
              role="switch"
              checked={conferencia}
              disabled={ocupado}
              onChange={(e) => {
                const nova = e.target.checked;
                void executar(() => api.mudarAutomacao(true, nova));
              }}
            />
            Conferir com o Claude antes de entrar
          </label>
          <p className="dica">
            {conferencia
              ? "O que entraria sozinho espera o Claude Opus conferir. Ele roda no notebook, de hora em hora."
              : "Desligada: o que passa nas conferências automáticas entra na hora."}
            {esperando > 0 && <> {contar(esperando, "card", "cards")} esperando a conferência.</>}
          </p>
        </>
      )}
    </section>
  );
}

const QUANDO = new Intl.DateTimeFormat("pt-BR", {
  day: "2-digit",
  month: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
});

export function UltimoLote({
  lote,
  api,
  ocupado,
  executar,
}: Props & { lote: NonNullable<Automacao["lote"]> }) {
  return (
    <section className="grupo" aria-label="Aprovados de uma vez">
      <p className="dica">
        Aprovados de uma vez em {QUANDO.format(new Date(lote.aprovado_em))}:{" "}
        {contar(lote.nao_vistos, "card ainda não visto", "cards ainda não vistos")}.
      </p>
      <div className="acoes">
        <button
          type="button"
          disabled={ocupado}
          onClick={() => void executar(() => api.desfazerLote())}
        >
          Devolver à fila
        </button>
      </div>
    </section>
  );
}

export function AprovarTudo({
  propostas,
  api,
  ocupado,
  executar,
}: Props & { propostas: PropostasDoConceito[] }) {
  const [confirmando, setConfirmando] = useState(false);
  // Só o que está na tela: o que chegar depois continua esperando.
  const cardIds = propostas.flatMap((p) => p.cards.map((card) => card.id));
  const conceitoIds = propostas.filter((p) => p.situacao === "proposto").map((p) => p.conceito_id);
  if (cardIds.length < 2) return null;
  const cards = contar(cardIds.length, "card", "cards");

  if (!confirmando) {
    return (
      <div className="acoes aprovar-tudo">
        <button
          type="button"
          disabled={ocupado}
          onClick={() => {
            setConfirmando(true);
          }}
        >
          Aprovar tudo o que espera ({cards})
        </button>
      </div>
    );
  }

  return (
    <div className="confirmacao aprovar-tudo">
      <p>
        Aprovar {cards} de {contar(propostas.length, "conceito", "conceitos")} sem olhar um por um?
        Eles entram na fila de novos, no ritmo de cada dia, e dá para devolver os que você ainda não
        tiver visto.
      </p>
      <div className="acoes">
        <button
          type="button"
          className="principal"
          disabled={ocupado}
          onClick={() => void executar(() => api.aprovarTudo(conceitoIds, cardIds))}
        >
          Sim, aprovar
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
  );
}

export function EntrouSozinho({
  entraram,
  api,
  ocupado,
  executar,
}: Props & { entraram: EntradaAutomatica[] }) {
  return (
    <section className="grupo" aria-labelledby="entrou-sozinho">
      <header className="cabeca-do-grupo">
        <h2 id="entrou-sozinho">Entrou sozinho</h2>
        <span className="area">{contar(entraram.length, "card", "cards")} em 7 dias</span>
      </header>
      <ul className="cards-propostos">
        {entraram.map((card) => (
          <li key={card.card_id}>
            <CardQueEntrou card={card} api={api} ocupado={ocupado} executar={executar} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function CardQueEntrou({ card, api, ocupado, executar }: Props & { card: EntradaAutomatica }) {
  // A resposta fica escondida: ver antes de tentar lembrar estraga a revisão.
  const [comResposta, setComResposta] = useState(false);
  return (
    <article className="card-proposto" aria-label={`Entrou: ${card.frente}`}>
      <p className="area">{card.conceito}</p>
      <p className="frente">{card.frente}</p>
      {card.conferencia != null && (
        <p className="dica">
          {card.conferencia.veredito === "corrigir"
            ? "Corrigido pelo Claude"
            : "Conferido pelo Claude"}
        </p>
      )}
      {comResposta && <p className="verso">{card.verso}</p>}
      {comResposta && card.conferencia?.veredito === "corrigir" && (
        <>
          <p className="dica">{card.conferencia.motivo}</p>
          <p className="dica">
            Antes: {card.conferencia.antes_frente} → {card.conferencia.antes_verso}
          </p>
        </>
      )}
      <div className="acoes">
        <button
          type="button"
          onClick={() => {
            setComResposta((antes) => !antes);
          }}
        >
          {comResposta ? "Esconder resposta" : "Conferir resposta"}
        </button>
        <button
          type="button"
          className="perigo"
          disabled={ocupado}
          onClick={() => void executar(() => api.suspenderCard(card.card_id))}
        >
          Tirar da revisão
        </button>
      </div>
    </article>
  );
}
