// Os conceitos ligados a um módulo (ADR 0061). Ligar ou desligar não mexe em conceito nem em card.
import { useState } from "react";

import { type Conceito, type Modulo } from "../api/cliente";
import { contar } from "../texto";

interface Props {
  modulo: Modulo;
  /** Os aprovados; um ligado que não esteja aqui continua ligado, só não aparece. */
  conceitos: Conceito[];
  ocupado: boolean;
  salvar: (conceitoIds: string[], aoDarCerto: () => void) => void;
}

/** Sem acento e sem maiúscula, para a busca. */
function simplificar(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

export function ConceitosDoModulo({ modulo, conceitos, ocupado, salvar }: Props) {
  // null: fechado; senão, o que está marcado agora.
  const [marcados, setMarcados] = useState<Set<string> | null>(null);
  const [busca, setBusca] = useState("");
  const ligados = conceitos.filter((c) => modulo.conceito_ids.includes(c.id));

  if (marcados === null) {
    return (
      <div className="conceitos-do-modulo">
        {ligados.length > 0 && (
          <ul>
            {ligados.map((conceito) => (
              <li key={conceito.id}>
                <a href={`#/conceitos/${conceito.id}`}>{conceito.nome}</a>
              </li>
            ))}
          </ul>
        )}
        <button
          type="button"
          className="adicionar-material"
          aria-label={`Ligar conceitos a ${modulo.nome}`}
          onClick={() => {
            setBusca("");
            setMarcados(new Set(modulo.conceito_ids));
          }}
        >
          + Conceitos
        </button>
      </div>
    );
  }

  const palavras = simplificar(busca).split(/\s+/).filter(Boolean);
  const achados = conceitos
    .filter((c) => {
      const onde = simplificar(`${c.nome} ${c.area ?? ""}`);
      return palavras.every((palavra) => onde.includes(palavra));
    })
    .sort((a, b) => (a.area ?? "").localeCompare(b.area ?? "", "pt-BR"));
  const alternar = (id: string) => {
    const novos = new Set(marcados);
    if (!novos.delete(id)) novos.add(id);
    setMarcados(novos);
  };

  return (
    <form
      className="formulario"
      aria-label={`Conceitos de ${modulo.nome}`}
      onSubmit={(e) => {
        e.preventDefault();
        salvar([...marcados], () => {
          setMarcados(null);
        });
      }}
    >
      <label>
        Buscar conceito ou área
        <input
          type="search"
          value={busca}
          onChange={(e) => {
            setBusca(e.target.value);
          }}
        />
      </label>
      <div className="escolha-de-conceitos">
        {achados.map((conceito) => (
          <label key={conceito.id} className="marcar">
            <input
              type="checkbox"
              checked={marcados.has(conceito.id)}
              onChange={() => {
                alternar(conceito.id);
              }}
            />
            <span>
              {conceito.nome} <small>{conceito.area}</small>
            </span>
          </label>
        ))}
        {achados.length === 0 && <p className="dica">Nenhum conceito aprovado com essa busca.</p>}
      </div>
      <p className="dica">{contar(marcados.size, "conceito marcado", "conceitos marcados")}</p>
      <div className="acoes">
        <button type="submit" disabled={ocupado}>
          Salvar
        </button>
        <button
          type="button"
          onClick={() => {
            setMarcados(null);
          }}
        >
          Cancelar
        </button>
      </div>
    </form>
  );
}
