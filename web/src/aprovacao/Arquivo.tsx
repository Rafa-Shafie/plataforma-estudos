// O Arquivo na aba Aprovar (ADR 0045): guardar áreas que não se está estudando e trazê-las de
// volta. Nenhuma regra mora aqui: quem decide o que muda é o servidor.
import { useState } from "react";

import type { ApiDeAprovacao, Arquivo, CardsDaArea } from "../api/cliente";
import { contar } from "../texto";
import type { Executar } from "./Aprovacao";

interface Props {
  api: ApiDeAprovacao;
  ocupado: boolean;
  executar: Executar;
}

const nomeDa = (area: string | null) => area ?? "Sem área";
const emCards = (quantos: number) => contar(quantos, "card", "cards");

export function SecaoDoArquivo({ arquivo, ...props }: Props & { arquivo: Arquivo }) {
  if (arquivo.em_uso.length === 0 && arquivo.arquivadas.length === 0) return null;
  return (
    <section className="grupo" aria-labelledby="arquivo">
      <header className="cabeca-do-grupo">
        <h2 id="arquivo">Arquivo</h2>
      </header>
      <p className="dica">
        Guarde o que não está estudando agora. Sai da revisão e desta tela, e nada é apagado.
      </p>
      {arquivo.em_uso.length > 0 && <Guardar areas={arquivo.em_uso} {...props} />}
      {arquivo.arquivadas.map((area) => (
        <Guardada key={nomeDa(area.area)} area={area} {...props} />
      ))}
    </section>
  );
}

function Guardar({ areas, api, ocupado, executar }: Props & { areas: CardsDaArea[] }) {
  const [escolhidas, setEscolhidas] = useState<(string | null)[]>([]);
  const total = areas
    .filter((a) => escolhidas.includes(a.area))
    .reduce((soma, a) => soma + a.cards, 0);

  const alternar = (area: string | null) => {
    setEscolhidas((antes) =>
      antes.includes(area) ? antes.filter((outra) => outra !== area) : [...antes, area],
    );
  };

  return (
    <details className="areas">
      <summary>Escolher áreas para guardar</summary>
      <ul>
        {areas.map((a) => (
          <li key={nomeDa(a.area)}>
            <label>
              <input
                type="checkbox"
                checked={escolhidas.includes(a.area)}
                onChange={() => {
                  alternar(a.area);
                }}
              />
              {nomeDa(a.area)} ({emCards(a.cards)})
            </label>
          </li>
        ))}
      </ul>
      <div className="acoes">
        <button
          type="button"
          onClick={() => {
            setEscolhidas(areas.map((a) => a.area));
          }}
        >
          Marcar todas
        </button>
        <button
          type="button"
          className="principal"
          disabled={ocupado || total === 0}
          onClick={() =>
            void executar(() => api.arquivarAreas(escolhidas)).then((deuCerto) => {
              if (deuCerto) setEscolhidas([]);
            })
          }
        >
          Guardar {emCards(total)}
        </button>
      </div>
    </details>
  );
}

function Guardada({ area, api, ocupado, executar }: Props & { area: CardsDaArea }) {
  const [confirmando, setConfirmando] = useState(false);
  const nome = nomeDa(area.area);
  return (
    <article className="card-proposto" aria-label={`No Arquivo: ${nome}`}>
      <p className="frente">
        {nome} <span className="area">{emCards(area.cards)}</span>
      </p>
      {confirmando ? (
        <>
          <p>Trazer de volta? O que já foi respondido recomeça como novo.</p>
          <div className="acoes">
            <button
              type="button"
              className="principal"
              disabled={ocupado}
              onClick={() => void executar(() => api.trazerDeVolta([area.area]))}
            >
              Sim, trazer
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
        </>
      ) : (
        <div className="acoes">
          <button
            type="button"
            onClick={() => {
              setConfirmando(true);
            }}
          >
            Trazer de volta
          </button>
        </div>
      )}
    </article>
  );
}
