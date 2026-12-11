// A fila de aprendizado (ADR 0047): o que falta estudar. Não é revisão: nada aqui vira card.
// A ordem vem do servidor; a tela só separa por andamento.
import { useEffect, useRef, useState } from "react";

import {
  mensagemDe,
  type Andamento,
  type ApiDaFila,
  type ItemDaFila,
  type MudancaNaFila,
  type Prioridade,
  type TipoDeOrigem,
} from "../api/cliente";

const SECOES: [Andamento, string][] = [
  ["em_estudo", "Em estudo"],
  ["pendente", "Pendentes"],
  ["adiado", "Adiados"],
  ["estudado", "Estudados"],
];

const ANDAMENTOS: Record<Andamento, string> = {
  pendente: "Pendente",
  em_estudo: "Em estudo",
  estudado: "Estudado",
  adiado: "Adiado",
};

const PRIORIDADES: Record<Prioridade, string> = {
  alta: "Alta",
  media: "Média",
  baixa: "Baixa",
};

const ORIGENS: Record<TipoDeOrigem, string> = {
  projeto: "Projeto",
  curso: "Curso",
  livro: "Livro",
  artigo: "Artigo",
  conversa: "Conversa",
  outro: "Outro",
};

const DIA = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" });

type Carga =
  | { fase: "carregando" }
  | { fase: "pronta"; itens: ItemDaFila[] }
  | { fase: "falha"; mensagem: string };

type Mudar = (itemId: string, mudanca: MudancaNaFila) => void;

export function Aprender({ api }: { api: ApiDaFila }) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const emAndamento = useRef(false);

  useEffect(() => {
    let ignorar = false;
    api.buscarFila().then(
      (itens) => {
        if (!ignorar) setCarga({ fase: "pronta", itens });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao]);

  const mudar: Mudar = (itemId, mudanca) => {
    // Uma mudança por vez: a lista é recarregada antes da próxima.
    if (emAndamento.current) return;
    emAndamento.current = true;
    setOcupado(true);
    setErro(null);
    void api
      .mudarItemDaFila(itemId, mudanca)
      .then(
        () => {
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

  return (
    <main className="aprovacao">
      <header className="topo">
        <h1>Aprender</h1>
      </header>

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {carga.fase === "pronta" && carga.itens.length === 0 && (
        <section className="aviso">
          <h2>A fila está vazia</h2>
          <p>
            Quando o ChatGPT ou o Claude notarem algo que você precisa aprender, aparece aqui. A
            fila não cria card: eles vêm depois que você estudar.
          </p>
        </section>
      )}
      {carga.fase === "pronta" &&
        SECOES.map(([andamento, titulo]) => {
          const daSecao = carga.itens.filter((item) => item.andamento === andamento);
          if (daSecao.length === 0) return null;
          return (
            <section key={andamento} className="grupo" aria-labelledby={`fila-${andamento}`}>
              <h2 id={`fila-${andamento}`} className="titulo-da-secao">
                {titulo}
              </h2>
              <ul className="cards-propostos">
                {daSecao.map((item) => (
                  <li key={item.item_id}>
                    <Item item={item} ocupado={ocupado} mudar={mudar} />
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
    </main>
  );
}

function Item({ item, ocupado, mudar }: { item: ItemDaFila; ocupado: boolean; mudar: Mudar }) {
  const origem = ORIGENS[item.origem];
  return (
    <article className="card-proposto" aria-label={item.nome}>
      <h3 className="frente">{item.nome}</h3>
      <p className="area">
        {item.area} · Prioridade {PRIORIDADES[item.prioridade].toLowerCase()}
      </p>
      <p className="porque">{item.contexto}</p>
      {item.aprofundamento !== null && <p className="porque">{item.aprofundamento}</p>}
      <p className="dica">
        {item.origem_detalhe === null ? origem : `${origem}: ${item.origem_detalhe}`} · registrado
        em {DIA.format(new Date(item.registrado_em))}
      </p>
      {item.conceito_id !== null && <span className="selo selo-neutro">Já está no Sabiá</span>}
      <div className="escolhas">
        <label>
          Prioridade
          <select
            value={item.prioridade}
            disabled={ocupado}
            onChange={(e) => {
              mudar(item.item_id, { prioridade: e.target.value as Prioridade });
            }}
          >
            {Object.entries(PRIORIDADES).map(([valor, nome]) => (
              <option key={valor} value={valor}>
                {nome}
              </option>
            ))}
          </select>
        </label>
        <label>
          Andamento
          <select
            value={item.andamento}
            disabled={ocupado}
            onChange={(e) => {
              mudar(item.item_id, { andamento: e.target.value as Andamento });
            }}
          >
            {Object.entries(ANDAMENTOS).map(([valor, nome]) => (
              <option key={valor} value={valor}>
                {nome}
              </option>
            ))}
          </select>
        </label>
      </div>
    </article>
  );
}
