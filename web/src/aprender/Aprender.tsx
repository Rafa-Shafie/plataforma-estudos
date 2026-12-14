// A fila de aprendizado (ADR 0047): o que falta estudar. Não é revisão: nada aqui vira card.
// A ordem vem do servidor; a tela só separa por andamento. Descartar tira da fila e guarda à
// parte, com volta (ADR 0050).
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

interface AcoesDoItem {
  mudar: Mudar;
  descartar: (item: ItemDaFila) => void;
}

export function Aprender({ api }: { api: ApiDaFila }) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const emAndamento = useRef(false);
  const [recemDescartado, setRecemDescartado] = useState<ItemDaFila | null>(null);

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

  const executar = (acao: () => Promise<void>, aoDarCerto?: () => void) => {
    // Uma mudança por vez: a lista é recarregada antes da próxima.
    if (emAndamento.current) return;
    emAndamento.current = true;
    setOcupado(true);
    setErro(null);
    void acao()
      .then(
        () => {
          aoDarCerto?.();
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

  const mudar: Mudar = (itemId, mudanca) => {
    executar(() => api.mudarItemDaFila(itemId, mudanca));
  };
  const descartar = (item: ItemDaFila) => {
    executar(
      () => api.descartarItemDaFila(item.item_id),
      () => {
        setRecemDescartado(item);
      },
    );
  };
  const restaurar = (itemId: string) => {
    executar(
      () => api.restaurarItemDaFila(itemId),
      () => {
        setRecemDescartado(null);
      },
    );
  };
  const itens = carga.fase === "pronta" ? carga.itens : [];
  const naFila = itens.filter((item) => item.descartado_em === null);
  const descartados = itens.filter((item) => item.descartado_em !== null);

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
      {recemDescartado !== null && (
        <div role="status" className="desfazer">
          <span>“{recemDescartado.nome}” foi descartado.</span>
          <button
            type="button"
            disabled={ocupado}
            onClick={() => {
              restaurar(recemDescartado.item_id);
            }}
          >
            Desfazer
          </button>
        </div>
      )}
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {carga.fase === "pronta" && naFila.length === 0 && (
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
          const daSecao = naFila.filter((item) => item.andamento === andamento);
          if (daSecao.length === 0) return null;
          return (
            <section key={andamento} className="grupo" aria-labelledby={`fila-${andamento}`}>
              <h2 id={`fila-${andamento}`} className="titulo-da-secao">
                {titulo}
              </h2>
              <ul className="cards-propostos">
                {daSecao.map((item) => (
                  <li key={item.item_id}>
                    <Item item={item} ocupado={ocupado} mudar={mudar} descartar={descartar} />
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      {descartados.length > 0 && (
        <details className="descartados">
          <summary>Descartados ({descartados.length})</summary>
          <p className="dica">Fora da fila. O assistente não registra esses assuntos de novo.</p>
          <ul>
            {descartados.map((item) => (
              <li key={item.item_id}>
                <span>
                  {item.nome} <span className="area">{item.area}</span>
                </span>
                <button
                  type="button"
                  aria-label={`Restaurar ${item.nome}`}
                  disabled={ocupado}
                  onClick={() => {
                    restaurar(item.item_id);
                  }}
                >
                  Restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </main>
  );
}

type PropsDoItem = AcoesDoItem & { item: ItemDaFila; ocupado: boolean };

function Item({ item, ocupado, mudar, descartar }: PropsDoItem) {
  const origem = ORIGENS[item.origem];
  const [confirmando, setConfirmando] = useState(false);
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
      {confirmando ? (
        <div className="confirmacao">
          <p>Descartar este item? Ele sai da fila, e o assistente não registra de novo.</p>
          <div className="acoes">
            <button
              type="button"
              className="perigo"
              disabled={ocupado}
              onClick={() => {
                setConfirmando(false);
                descartar(item);
              }}
            >
              Confirmar descarte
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
        <div className="acoes">
          <button
            type="button"
            className="perigo"
            disabled={ocupado}
            onClick={() => {
              setConfirmando(true);
            }}
          >
            Descartar
          </button>
        </div>
      )}
    </article>
  );
}
