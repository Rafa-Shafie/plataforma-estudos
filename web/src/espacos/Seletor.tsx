// O seletor do topo: mostra o espaço aberto e o que espera nos outros (ADR 0064).
import { useState } from "react";

import type { Espaco } from "./divisao";

interface Props {
  espacos: readonly Espaco[];
  atual: Espaco;
  /** Quantas decisões esperam na aba Aprovar, por espaço. */
  paraAprovar: ReadonlyMap<string, number>;
  aoEscolher: (espacoId: string) => void;
}

export function Seletor({ espacos, atual, paraAprovar, aoEscolher }: Props) {
  const [aberto, setAberto] = useState(false);
  const aprovar = (espaco: Espaco) => paraAprovar.get(espaco.id) ?? 0;
  const algoNosOutros = espacos.some(
    (e) => e.id !== atual.id && (e.para_revisar > 0 || aprovar(e) > 0),
  );

  return (
    <nav
      className="seletor-de-espaco"
      aria-label="Espaço"
      onKeyDown={(evento) => {
        if (evento.key === "Escape") setAberto(false);
      }}
    >
      <button
        type="button"
        className="espaco-atual"
        aria-expanded={aberto}
        onClick={() => {
          setAberto((antes) => !antes);
        }}
      >
        <span className="so-leitor">Espaço: </span>
        {atual.nome}
        <span aria-hidden="true"> ▾</span>
        {algoNosOutros && !aberto && (
          <span className="aviso-dos-outros">
            <span className="so-leitor"> (há cards em outro espaço)</span>
          </span>
        )}
      </button>
      {aberto && (
        <ul>
          {espacos.map((espaco) => (
            <li key={espaco.id}>
              <button
                type="button"
                aria-current={espaco.id === atual.id ? "true" : undefined}
                onClick={() => {
                  setAberto(false);
                  aoEscolher(espaco.id);
                }}
              >
                <span>{espaco.nome}</span>{" "}
                <span className="espera-do-espaco">{descrever(espaco, aprovar(espaco))}</span>
              </button>
            </li>
          ))}
          <li>
            <a href="#/espacos">Gerenciar espaços</a>
          </li>
        </ul>
      )}
    </nav>
  );
}

function descrever({ para_revisar }: Espaco, aprovar: number): string {
  const partes = [
    para_revisar > 0 ? `${String(para_revisar)} para revisar` : null,
    aprovar > 0 ? `${String(aprovar)} para aprovar` : null,
  ].filter((parte) => parte !== null);
  return partes.length === 0 ? "nada esperando" : partes.join(" · ");
}
