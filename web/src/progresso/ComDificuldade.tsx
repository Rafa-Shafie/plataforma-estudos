// Pré-requisitos com dificuldade (ADR 0062): contagens dos últimos 30 dias, não domínio.
// Não depende do período escolhido na aba.
import { useEffect, useState } from "react";

import { mensagemDe, type ApiDeProgresso, type PrerequisitoComDificuldade } from "../api/cliente";
import { Secao } from "./pecas";

export function ComDificuldade({ api }: { api: ApiDeProgresso }) {
  const [itens, setItens] = useState<PrerequisitoComDificuldade[]>([]);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    let ignorar = false;
    api.buscarPrerequisitosComDificuldade().then(
      (dados) => {
        if (!ignorar) setItens(dados);
      },
      (falha: unknown) => {
        if (!ignorar) setErro(mensagemDe(falha));
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api]);

  if (erro !== null) {
    return (
      <p role="alert" className="erro">
        {erro}
      </p>
    );
  }
  if (itens.length === 0) return null;
  return (
    <Secao id="com-dificuldade" titulo="Pré-requisitos com dificuldade">
      <p className="dica">
        Outros conceitos dependem deles e houve “errei” ou “difícil” nos últimos 30 dias.
      </p>
      <ul className="enganos">
        {itens.map((item) => (
          <li key={item.conceito_id}>
            <p>
              <a href={`#/conceitos/${item.conceito_id}`}>{item.nome}</a>
            </p>
            <p className="dica">
              {`${String(item.errei)} errei · ${String(item.dificil)} difícil · base para ${item.base_para.join(", ")}`}
            </p>
          </li>
        ))}
      </ul>
    </Secao>
  );
}
