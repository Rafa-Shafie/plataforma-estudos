// Os pré-requisitos de um conceito (ADR 0062): do que ele precisa e para o que é base.
// Ligar ou tirar não mexe em conceito, card nem agenda.
import { useEffect, useState } from "react";

import {
  mensagemDe,
  type ApiDeConceitos,
  type Conceito,
  type ConceitoLigado,
  type EvidenciaDoConceito,
  type PrerequisitosDoConceito,
} from "../api/cliente";

interface Props {
  api: ApiDeConceitos;
  conceitoId: string;
  /** Os aprovados, de onde se escolhe o pré-requisito. */
  conceitos: Conceito[];
}

/** Sem acento e sem maiúscula, para a busca. */
function simplificar(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

export function Prerequisitos({ api, conceitoId, conceitos }: Props) {
  const [ligacoes, setLigacoes] = useState<PrerequisitosDoConceito | null>(null);
  const [versao, setVersao] = useState(0);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [niveis, setNiveis] = useState(new Map<string, EvidenciaDoConceito["nivel"]>());
  // null: a escolha está fechada.
  const [busca, setBusca] = useState<string | null>(null);

  useEffect(() => {
    let ignorar = false;
    api.buscarPrerequisitos(conceitoId).then(
      (dados) => {
        if (!ignorar) setLigacoes(dados);
      },
      (falha: unknown) => {
        if (!ignorar) setErro(mensagemDe(falha));
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, conceitoId, versao]);

  // O nível de evidência chega depois; sem ele, a lista continua útil.
  useEffect(() => {
    const ids = [...(ligacoes?.precisa_de ?? []), ...(ligacoes?.base_para ?? [])].map((c) => c.id);
    if (ids.length === 0) return;
    let ignorar = false;
    api.buscarEvidencia(ids).then(
      (achados) => {
        if (!ignorar) setNiveis(new Map(achados.map((a) => [a.conceito_id, a.nivel])));
      },
      (falha: unknown) => {
        if (!ignorar) setErro(mensagemDe(falha));
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, ligacoes]);

  async function mandar(acao: () => Promise<void>) {
    if (enviando) return;
    setEnviando(true);
    setErro(null);
    try {
      await acao();
      setBusca(null);
      setVersao((anterior) => anterior + 1);
    } catch (falha) {
      setErro(mensagemDe(falha));
    } finally {
      setEnviando(false);
    }
  }

  // Fora os já ligados e os que precisam dele, que fechariam um ciclo direto.
  const jaLigados = new Set(
    [...(ligacoes?.precisa_de ?? []), ...(ligacoes?.base_para ?? [])].map((c) => c.id),
  );
  const palavras = simplificar(busca ?? "")
    .split(/\s+/)
    .filter(Boolean);
  const candidatos = conceitos
    .filter((c) => c.id !== conceitoId && !jaLigados.has(c.id))
    .filter((c) => {
      const onde = simplificar(`${c.nome} ${c.area ?? ""}`);
      return palavras.every((palavra) => onde.includes(palavra));
    })
    .sort((a, b) => (a.area ?? "").localeCompare(b.area ?? "", "pt-BR"));

  return (
    <section className="grupo prerequisitos" aria-labelledby="titulo-dos-prerequisitos">
      <h2 id="titulo-dos-prerequisitos">Pré-requisitos</h2>

      {ligacoes !== null && (
        <>
          <h3>Precisa de</h3>
          {ligacoes.precisa_de.length === 0 && <p className="dica">Nada ligado.</p>}
          <ul>
            {ligacoes.precisa_de.map((outro) => (
              <li key={outro.id}>
                <span>
                  <Nome conceito={outro} />
                  <Nivel de={niveis.get(outro.id)} />
                </span>
                <button
                  type="button"
                  disabled={enviando}
                  aria-label={`Tirar pré-requisito: ${outro.nome}`}
                  onClick={() => void mandar(() => api.tirarPrerequisito(conceitoId, outro.id))}
                >
                  Tirar
                </button>
              </li>
            ))}
          </ul>

          {busca === null ? (
            <button
              type="button"
              onClick={() => {
                setErro(null);
                setBusca("");
              }}
            >
              + Pré-requisito
            </button>
          ) : (
            <div className="formulario">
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
                {candidatos.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    disabled={enviando}
                    onClick={() => void mandar(() => api.ligarPrerequisito(conceitoId, c.id))}
                  >
                    {c.nome} <small>{c.area}</small>
                  </button>
                ))}
                {candidatos.length === 0 && (
                  <p className="dica">Nenhum conceito aprovado com essa busca.</p>
                )}
              </div>
              <button
                type="button"
                onClick={() => {
                  setBusca(null);
                }}
              >
                Cancelar
              </button>
            </div>
          )}

          {ligacoes.base_para.length > 0 && (
            <>
              <h3>É base para</h3>
              <ul>
                {ligacoes.base_para.map((outro) => (
                  <li key={outro.id}>
                    <span>
                      <Nome conceito={outro} />
                      <Nivel de={niveis.get(outro.id)} />
                    </span>
                  </li>
                ))}
              </ul>
            </>
          )}

          {ligacoes.tirados.length > 0 && (
            <>
              <h3>Que você tirou</h3>
              <ul>
                {ligacoes.tirados.map((outro) => (
                  <li key={outro.id}>
                    <Nome conceito={outro} />
                    <button
                      type="button"
                      disabled={enviando}
                      aria-label={`Devolver pré-requisito: ${outro.nome}`}
                      onClick={() => void mandar(() => api.ligarPrerequisito(conceitoId, outro.id))}
                    >
                      Devolver
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}
        </>
      )}

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
    </section>
  );
}

const NIVEIS: Record<EvidenciaDoConceito["nivel"], string> = {
  nao_testado: "não testado",
  pouca_evidencia: "pouca evidência",
  estimativa_firme: "estimativa firme",
};

function Nivel({ de }: { de: EvidenciaDoConceito["nivel"] | undefined }) {
  return de === undefined ? null : <small className="nivel-de-evidencia">{NIVEIS[de]}</small>;
}

/** Só o aprovado tem página; o proposto aparece sem link. */
function Nome({ conceito }: { conceito: ConceitoLigado }) {
  return conceito.situacao === "aprovado" ? (
    <a href={`#/conceitos/${conceito.id}`}>{conceito.nome}</a>
  ) : (
    <span>{conceito.nome} (esperando aprovação)</span>
  );
}
