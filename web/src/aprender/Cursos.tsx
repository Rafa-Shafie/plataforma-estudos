// Os cursos e módulos (ADR 0061): o que se estuda, onde e em que ordem. Nada aqui cria conceito
// nem card. Nada é apagado: o que se remove volta por aqui.
import { useEffect, useRef, useState } from "react";

import { lerNivel, NIVEIS } from "../aprovacao/nivel";
import {
  mensagemDe,
  type ApiDeConceitos,
  type ApiDeCursos,
  type Conceito,
  type Curso,
  type DadosDoCurso,
  type Modulo,
  type OrigemDoCurso,
} from "../api/cliente";
import { ChaveDeAprender } from "../Chave";
import { ConceitosDoModulo } from "./ConceitosDoModulo";
import { Materiais } from "./Materiais";

const ORIGENS: Record<OrigemDoCurso, string> = {
  faculdade: "Faculdade",
  autoral: "Meu",
  externo: "Externo",
};

type ApiDaTela = ApiDeCursos &
  Pick<ApiDeConceitos, "listarConceitos" | "buscarFoco" | "mudarFocoDoCurso">;

type Carga =
  | { fase: "carregando" }
  | { fase: "pronta"; cursos: Curso[] }
  | { fase: "falha"; mensagem: string };

/** Faz uma mudança e recarrega a lista; `aoDarCerto` limpa o que foi digitado. */
type Executar = (acao: () => Promise<unknown>, aoDarCerto?: () => void) => void;

interface Props {
  api: ApiDaTela;
  ocupado: boolean;
  executar: Executar;
}

export function Cursos({ api }: { api: ApiDaTela }) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [criando, setCriando] = useState(false);
  const emAndamento = useRef(false);
  const [conceitos, setConceitos] = useState<Conceito[]>([]);
  const [emFoco, setEmFoco] = useState<string[]>([]);

  // Sem a lista de conceitos ou o foco, a tela dos cursos funciona do mesmo jeito.
  useEffect(() => {
    let ignorar = false;
    api.listarConceitos().then(
      (lista) => {
        if (!ignorar) setConceitos(lista);
      },
      () => undefined,
    );
    api.buscarFoco().then(
      (foco) => {
        if (!ignorar) setEmFoco(foco.cursos);
      },
      () => undefined,
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao]);

  useEffect(() => {
    let ignorar = false;
    api.buscarCursos().then(
      (cursos) => {
        if (!ignorar) setCarga({ fase: "pronta", cursos });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao]);

  // Uma mudança por vez: a lista é recarregada antes da próxima.
  const executar: Executar = (acao, aoDarCerto) => {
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

  const cursos = carga.fase === "pronta" ? carga.cursos : [];
  const presentes = cursos.filter((c) => !c.removido);
  const removidos = cursos.filter((c) => c.removido);
  const props = { api, ocupado, executar };

  return (
    <main className="aprovacao">
      <header className="topo">
        <h1>Aprender</h1>
      </header>
      <ChaveDeAprender parte="cursos" />

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {criando ? (
        <FormularioDoCurso
          titulo="Novo curso"
          ocupado={ocupado}
          salvar={(dados) => {
            executar(
              () => api.criarCurso(dados),
              () => {
                setCriando(false);
              },
            );
          }}
          cancelar={() => {
            setCriando(false);
          }}
        />
      ) : (
        <div className="acoes novo-curso">
          <button
            type="button"
            onClick={() => {
              setCriando(true);
            }}
          >
            Novo curso
          </button>
        </div>
      )}
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {carga.fase === "pronta" && presentes.length === 0 && (
        <p className="dica">
          Nenhum curso ainda. Cadastre uma disciplina da faculdade ou um curso seu, com os módulos
          na ordem em que vai estudar.
        </p>
      )}
      {presentes.map((curso) => (
        <CartaoDoCurso
          key={curso.id}
          curso={curso}
          conceitos={conceitos}
          emFoco={emFoco.includes(curso.id)}
          {...props}
        />
      ))}
      {removidos.length > 0 && (
        <details className="descartados">
          <summary>Removidos ({removidos.length})</summary>
          <ul>
            {removidos.map((curso) => (
              <li key={curso.id}>
                <span>{curso.nome}</span>
                <button
                  type="button"
                  aria-label={`Restaurar ${curso.nome}`}
                  disabled={ocupado}
                  onClick={() => {
                    executar(() => api.restaurarCurso(curso.id));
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

type PropsDoCartao = Props & { curso: Curso; conceitos: Conceito[]; emFoco: boolean };

function CartaoDoCurso({ curso, conceitos, emFoco, api, ocupado, executar }: PropsDoCartao) {
  const [editando, setEditando] = useState(false);
  const [removendo, setRemovendo] = useState(false);
  const [modulo, setModulo] = useState("");
  const presentes = curso.modulos.filter((m) => !m.removido);
  const removidos = curso.modulos.filter((m) => m.removido);
  const semConceito = presentes.every((m) => m.conceito_ids.length === 0);

  if (editando) {
    return (
      <FormularioDoCurso
        titulo={`Editar ${curso.nome}`}
        inicial={curso}
        ocupado={ocupado}
        salvar={(dados) => {
          executar(
            () => api.editarCurso(curso.id, dados),
            () => {
              setEditando(false);
            },
          );
        }}
        cancelar={() => {
          setEditando(false);
        }}
      />
    );
  }

  return (
    <article className="grupo" aria-label={curso.nome}>
      <div className="cabeca-da-area cabeca-do-curso">
        <h2 className="nome-do-curso">{curso.nome}</h2>
        {!curso.so_acompanhar && (
          <button
            type="button"
            className="focar"
            aria-pressed={emFoco}
            aria-label={`Foco em ${curso.nome}`}
            disabled={ocupado}
            onClick={() => {
              executar(() => api.mudarFocoDoCurso(curso.id, !emFoco));
            }}
          >
            {emFoco ? "Em foco" : "Focar"}
          </button>
        )}
      </div>
      <p className="dica">{resumo(curso)}</p>
      {emFoco && semConceito && (
        <p className="dica">
          Este curso está em foco, mas sem conceito ligado: nenhum card novo vem dele.
        </p>
      )}
      {presentes.length > 0 && (
        <ol className="modulos">
          {presentes.map((item) => (
            <ItemDeModulo
              key={item.id}
              cursoId={curso.id}
              modulo={item}
              conceitos={curso.so_acompanhar ? null : conceitos}
              api={api}
              ocupado={ocupado}
              executar={executar}
            />
          ))}
        </ol>
      )}
      <form
        className="formulario"
        onSubmit={(e) => {
          e.preventDefault();
          executar(
            () => api.adicionarModulo(curso.id, modulo),
            () => {
              setModulo("");
            },
          );
        }}
      >
        <label>
          Novo módulo
          <input
            value={modulo}
            maxLength={160}
            onChange={(e) => {
              setModulo(e.target.value);
            }}
          />
        </label>
        <button type="submit" disabled={ocupado || modulo.trim() === ""}>
          Adicionar módulo
        </button>
      </form>
      {removidos.length > 0 && (
        <details className="descartados">
          <summary>Módulos removidos ({removidos.length})</summary>
          <ul>
            {removidos.map((item) => (
              <li key={item.id}>
                <span>{item.nome}</span>
                <button
                  type="button"
                  aria-label={`Restaurar ${item.nome}`}
                  disabled={ocupado}
                  onClick={() => {
                    executar(() => api.restaurarModulo(curso.id, item.id));
                  }}
                >
                  Restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
      {removendo ? (
        <div className="confirmacao">
          <p>Remover este curso? Ele vai para Removidos e pode voltar.</p>
          <div className="acoes">
            <button
              type="button"
              className="perigo"
              disabled={ocupado}
              onClick={() => {
                executar(() => api.removerCurso(curso.id));
              }}
            >
              Remover
            </button>
            <button
              type="button"
              onClick={() => {
                setRemovendo(false);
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
            aria-label={`Editar ${curso.nome}`}
            onClick={() => {
              setEditando(true);
            }}
          >
            Editar curso
          </button>
          <button
            type="button"
            className="perigo"
            aria-label={`Remover ${curso.nome}`}
            onClick={() => {
              setRemovendo(true);
            }}
          >
            Remover curso
          </button>
        </div>
      )}
    </article>
  );
}

function resumo(curso: Curso): string {
  const partes = [ORIGENS[curso.origem]];
  if (curso.codigo !== null) partes.push(curso.codigo);
  if (curso.so_acompanhar) partes.push("Só acompanhar");
  else if (curso.nivel_alvo !== null) partes.push(`Meta: ${NIVEIS[curso.nivel_alvo]}`);
  return partes.join(" · ");
}

type PropsDoModulo = Props & {
  cursoId: string;
  modulo: Modulo;
  /** null: o curso é só para acompanhar e não se liga a conceitos. */
  conceitos: Conceito[] | null;
};

function ItemDeModulo(props: PropsDoModulo) {
  const { cursoId, modulo, conceitos, api, ocupado, executar } = props;
  const [nome, setNome] = useState<string | null>(null);

  if (nome !== null) {
    return (
      <li>
        <form
          className="formulario"
          onSubmit={(e) => {
            e.preventDefault();
            executar(
              () => api.renomearModulo(cursoId, modulo.id, nome),
              () => {
                setNome(null);
              },
            );
          }}
        >
          <label>
            Nome do módulo
            <input
              value={nome}
              maxLength={160}
              onChange={(e) => {
                setNome(e.target.value);
              }}
            />
          </label>
          <div className="acoes">
            <button type="submit" disabled={ocupado || nome.trim() === ""}>
              Salvar
            </button>
            <button
              type="button"
              onClick={() => {
                setNome(null);
              }}
            >
              Cancelar
            </button>
          </div>
        </form>
      </li>
    );
  }

  return (
    <li>
      <div className="linha-de-modulo">
        <span>{modulo.nome}</span>
        <div>
          <button
            type="button"
            aria-label={`Renomear ${modulo.nome}`}
            onClick={() => {
              setNome(modulo.nome);
            }}
          >
            Renomear
          </button>
          <button
            type="button"
            aria-label={`Remover ${modulo.nome}`}
            disabled={ocupado}
            onClick={() => {
              executar(() => api.removerModulo(cursoId, modulo.id));
            }}
          >
            Remover
          </button>
        </div>
      </div>
      <Materiais
        api={api}
        cursoId={cursoId}
        modulo={modulo}
        ocupado={ocupado}
        executar={executar}
      />
      {conceitos !== null && (
        <ConceitosDoModulo
          modulo={modulo}
          conceitos={conceitos}
          ocupado={ocupado}
          salvar={(ids, aoDarCerto) => {
            executar(() => api.ligarConceitos(cursoId, modulo.id, ids), aoDarCerto);
          }}
        />
      )}
    </li>
  );
}

interface PropsDoFormulario {
  titulo: string;
  inicial?: Curso;
  ocupado: boolean;
  salvar: (dados: DadosDoCurso) => void;
  cancelar: () => void;
}

function FormularioDoCurso({ titulo, inicial, ocupado, salvar, cancelar }: PropsDoFormulario) {
  const [nome, setNome] = useState(inicial?.nome ?? "");
  const [origem, setOrigem] = useState<OrigemDoCurso>(inicial?.origem ?? "faculdade");
  const [codigo, setCodigo] = useState(inicial?.codigo ?? "");
  const [nivel, setNivel] = useState(inicial?.nivel_alvo ?? null);
  const [soAcompanhar, setSoAcompanhar] = useState(inicial?.so_acompanhar ?? false);

  return (
    <form
      className="grupo formulario"
      aria-label={titulo}
      onSubmit={(e) => {
        e.preventDefault();
        salvar({
          nome,
          origem,
          codigo: codigo.trim() === "" ? null : codigo,
          nivel_alvo: soAcompanhar ? null : nivel,
          so_acompanhar: soAcompanhar,
        });
      }}
    >
      <label>
        Nome
        <input
          value={nome}
          maxLength={120}
          onChange={(e) => {
            setNome(e.target.value);
          }}
        />
      </label>
      <label>
        Origem
        <select
          value={origem}
          onChange={(e) => {
            setOrigem(e.target.value as OrigemDoCurso);
          }}
        >
          {Object.entries(ORIGENS).map(([valor, rotulo]) => (
            <option key={valor} value={valor}>
              {rotulo}
            </option>
          ))}
        </select>
      </label>
      <label>
        Código (opcional)
        <input
          value={codigo}
          maxLength={20}
          onChange={(e) => {
            setCodigo(e.target.value);
          }}
        />
      </label>
      <label className="marcar">
        <input
          type="checkbox"
          checked={soAcompanhar}
          onChange={(e) => {
            setSoAcompanhar(e.target.checked);
          }}
        />
        Só acompanhar (sem conceitos nem cards)
      </label>
      {!soAcompanhar && (
        <label>
          Nível que quero alcançar
          <select
            value={nivel ?? ""}
            onChange={(e) => {
              setNivel(lerNivel(e.target.value));
            }}
          >
            <option value="">Sem definir</option>
            {Object.entries(NIVEIS).map(([valor, rotulo]) => (
              <option key={valor} value={valor}>
                {rotulo}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className="acoes">
        <button type="submit" disabled={ocupado || nome.trim() === ""}>
          Salvar
        </button>
        <button type="button" onClick={cancelar}>
          Cancelar
        </button>
      </div>
    </form>
  );
}
