// Criar, dividir e ajustar os espaços (ADR 0064). Nenhuma regra mora aqui: o servidor decide.
import { useState, type SyntheticEvent } from "react";

import { mensagemDe, type ApiDeEspacos } from "../api/cliente";
import { contar } from "../texto";
import type { Espaco } from "./divisao";

interface Props {
  api: ApiDeEspacos;
  espacos: Espaco[];
  aoMudar: () => void;
}

type Executar = (acao: () => Promise<void>, recado?: string) => Promise<boolean>;

export function Espacos({ api, espacos, aoMudar }: Props) {
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [recado, setRecado] = useState<string | null>(null);

  const executar: Executar = async (acao, texto) => {
    if (ocupado) return false;
    setOcupado(true);
    setErro(null);
    setRecado(null);
    try {
      await acao();
      setRecado(texto ?? null);
      aoMudar();
      return true;
    } catch (falha) {
      setErro(mensagemDe(falha));
      return false;
    } finally {
      setOcupado(false);
    }
  };

  const total = espacos.reduce((soma, espaco) => soma + espaco.meta_de_novos, 0);

  return (
    <main className="aprovacao espacos">
      <header className="topo">
        <h1>Espaços</h1>
      </header>
      <p className="voltar">
        <a href="#/">← Voltar para a revisão</a>
      </p>
      <p className="dica">
        Cada espaço tem a própria revisão: os cards de um não aparecem nem gastam a meta do outro.
      </p>
      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {recado !== null && <p role="status">{recado}</p>}
      {espacos.length === 0 ? (
        <section className="aviso">
          <p>Não consegui buscar os espaços.</p>
          <button type="button" onClick={aoMudar}>
            Tentar de novo
          </button>
        </section>
      ) : (
        <p>
          Somando todos: <strong>{contar(total, "card novo", "cards novos")} por dia</strong>, mais
          as revisões deles.
        </p>
      )}

      {espacos.map((espaco, posicao) => (
        <UmEspaco
          key={espaco.id}
          espaco={espaco}
          espacos={espacos}
          posicao={posicao}
          api={api}
          ocupado={ocupado}
          executar={executar}
        />
      ))}

      <NovoEspaco
        ocupado={ocupado}
        criar={(nome) =>
          executar(
            () => api.criarEspaco(nome),
            `Espaço criado. O que chegar com a área “${nome}” já vai para ele.`,
          )
        }
      />
    </main>
  );
}

interface PropsDoEspaco {
  espaco: Espaco;
  espacos: Espaco[];
  posicao: number;
  api: ApiDeEspacos;
  ocupado: boolean;
  executar: Executar;
}

function UmEspaco({ espaco, espacos, posicao, api, ocupado, executar }: PropsDoEspaco) {
  const [renomeando, setRenomeando] = useState(false);
  const [nome, setNome] = useState(espaco.nome);
  const idDoTitulo = `espaco-${espaco.id}`;

  const trocarCom = (outra: number) => {
    const ids = espacos.map((e) => e.id);
    [ids[posicao], ids[outra]] = [ids[outra] ?? "", ids[posicao] ?? ""];
    void executar(() => api.ordenarEspacos(ids));
  };

  return (
    <section className="grupo" aria-labelledby={idDoTitulo}>
      <header className="cabeca-do-grupo">
        <h2 id={idDoTitulo}>{espaco.nome}</h2>
        {espaco.padrao && <span className="selo selo-neutro">padrão</span>}
      </header>
      {espaco.padrao && <p className="dica">Recebe toda área que ainda não tem espaço.</p>}

      {renomeando && (
        <form
          className="formulario"
          aria-label={`Renomear ${espaco.nome}`}
          onSubmit={(evento) => {
            evento.preventDefault();
            void executar(() => api.renomearEspaco(espaco.id, nome.trim())).then((deuCerto) => {
              if (deuCerto) setRenomeando(false);
            });
          }}
        >
          <label>
            Nome do espaço
            <input
              value={nome}
              maxLength={40}
              onChange={(e) => {
                setNome(e.target.value);
              }}
            />
          </label>
          <div className="acoes">
            <button type="submit" className="principal" disabled={ocupado || !nome.trim()}>
              Salvar nome
            </button>
            <button
              type="button"
              onClick={() => {
                setNome(espaco.nome);
                setRenomeando(false);
              }}
            >
              Cancelar
            </button>
          </div>
        </form>
      )}

      <Meta
        key={espaco.meta_de_novos}
        espaco={espaco}
        ocupado={ocupado}
        salvar={(meta) => void executar(() => api.mudarMetaDoEspaco(espaco.id, meta))}
      />

      {espaco.areas.length === 0 ? (
        <p className="dica">Nenhum conceito aqui ainda.</p>
      ) : (
        <details className="areas">
          <summary>{contar(espaco.areas.length, "área", "áreas")}</summary>
          <ul className="areas-do-espaco">
            {espaco.areas.map(({ area, conceitos }) => (
              <li key={area}>
                <span>
                  {area} ({contar(conceitos, "conceito", "conceitos")})
                </span>
                {espacos.length > 1 && (
                  <select
                    aria-label={`Mover ${area} para outro espaço`}
                    value=""
                    disabled={ocupado}
                    onChange={(e) => {
                      const destino = e.target.value;
                      void executar(() => api.moverArea(area, destino));
                    }}
                  >
                    <option value="">Mover para…</option>
                    {espacos
                      .filter((outro) => outro.id !== espaco.id)
                      .map((outro) => (
                        <option key={outro.id} value={outro.id}>
                          {outro.nome}
                        </option>
                      ))}
                  </select>
                )}
              </li>
            ))}
          </ul>
        </details>
      )}

      <div className="acoes">
        {!renomeando && (
          <button
            type="button"
            aria-label={`Renomear ${espaco.nome}`}
            onClick={() => {
              setRenomeando(true);
            }}
          >
            Renomear
          </button>
        )}
        {posicao > 0 && (
          <button
            type="button"
            disabled={ocupado}
            aria-label={`Subir ${espaco.nome}`}
            onClick={() => {
              trocarCom(posicao - 1);
            }}
          >
            ↑
          </button>
        )}
        {posicao < espacos.length - 1 && (
          <button
            type="button"
            disabled={ocupado}
            aria-label={`Descer ${espaco.nome}`}
            onClick={() => {
              trocarCom(posicao + 1);
            }}
          >
            ↓
          </button>
        )}
        {!espaco.padrao && espaco.areas.length === 0 && (
          <button
            type="button"
            className="perigo"
            disabled={ocupado}
            aria-label={`Tirar ${espaco.nome}`}
            onClick={() => void executar(() => api.tirarEspaco(espaco.id))}
          >
            Tirar
          </button>
        )}
      </div>
    </section>
  );
}

interface PropsDaMeta {
  espaco: Espaco;
  ocupado: boolean;
  salvar: (meta: number) => void;
}

function Meta({ espaco, ocupado, salvar }: PropsDaMeta) {
  const [texto, setTexto] = useState(String(espaco.meta_de_novos));
  const valida = /^\d{1,3}$/.test(texto);
  const mudou = valida && Number(texto) !== espaco.meta_de_novos;
  return (
    <form
      className="formulario meta-do-espaco"
      aria-label={`Meta de ${espaco.nome}`}
      onSubmit={(evento) => {
        evento.preventDefault();
        if (mudou) salvar(Number(texto));
      }}
    >
      <label>
        Cards novos por dia
        <input
          type="number"
          inputMode="numeric"
          min={0}
          max={100}
          value={texto}
          onChange={(e) => {
            setTexto(e.target.value);
          }}
        />
      </label>
      {mudou && (
        <button type="submit" disabled={ocupado}>
          Salvar meta
        </button>
      )}
      {valida && Number(texto) === 0 && (
        <p className="dica">Com zero, só voltam os cards que você já começou.</p>
      )}
    </form>
  );
}

function NovoEspaco({
  ocupado,
  criar,
}: {
  ocupado: boolean;
  criar: (nome: string) => Promise<boolean>;
}) {
  const [nome, setNome] = useState("");

  async function enviar(evento: SyntheticEvent) {
    evento.preventDefault();
    if (nome.trim() && (await criar(nome.trim()))) setNome("");
  }

  return (
    <form
      className="formulario grupo"
      aria-label="Novo espaço"
      onSubmit={(evento) => {
        void enviar(evento);
      }}
    >
      <h2>Novo espaço</h2>
      <p className="dica">Começa com 5 cards novos por dia; você muda quando quiser.</p>
      <label>
        Nome
        <input
          value={nome}
          maxLength={40}
          placeholder="Ex.: Inglês"
          onChange={(e) => {
            setNome(e.target.value);
          }}
        />
      </label>
      <button type="submit" disabled={ocupado || !nome.trim()}>
        Criar espaço
      </button>
    </form>
  );
}
