// A parte "Erros" da aba Progresso (ADR 0054): o que se erra em listas e simulados. As contas
// vêm do servidor; isto não muda o acerto dos cards.
import { useEffect, useState } from "react";

import { mensagemDe, type ApiDeErros, type CadernoDeErros, type Tentativa } from "../api/cliente";
import { ChaveDeProgresso } from "../Chave";
import { porAtividade, TIPOS_DE_ERRO } from "../tentativas";
import { contar, diaEMes, Secao } from "./pecas";

type Carga =
  | { fase: "carregando" }
  | { fase: "pronta"; caderno: CadernoDeErros; tentativas: Tentativa[] }
  | { fase: "falha"; mensagem: string };

export function Erros({ api }: { api: ApiDeErros }) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });
  const [versao, setVersao] = useState(0);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    let ignorar = false;
    Promise.all([api.buscarErros(), api.buscarTentativas()]).then(
      ([caderno, tentativas]) => {
        if (!ignorar) setCarga({ fase: "pronta", caderno, tentativas });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, versao]);

  const descartar = (tentativaId: string) => {
    setErro(null);
    void api.descartarTentativa(tentativaId).then(
      () => {
        setVersao((anterior) => anterior + 1);
      },
      (falha: unknown) => {
        setErro(mensagemDe(falha));
      },
    );
  };

  return (
    <main className="aprovacao">
      <header className="topo">
        <h1>Progresso</h1>
      </header>
      <ChaveDeProgresso parte="erros" />
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {carga.fase === "pronta" && (
        <>
          <Numeros caderno={carga.caderno} />
          <Registradas tentativas={carga.tentativas} descartar={descartar} />
        </>
      )}
    </main>
  );
}

function Numeros({ caderno }: { caderno: CadernoDeErros }) {
  if (caderno.questoes === 0) {
    return (
      <section className="aviso">
        <h2>Nenhuma questão confirmada</h2>
        <p>
          Mande o resultado de uma lista ou simulado ao ChatGPT ou ao Claude. Depois confirme na aba
          Aprovar.
        </p>
      </section>
    );
  }
  return (
    <>
      <p className="dica">
        Desde {diaEMes(caderno.desde)}: {contar(caderno.erros, "erro", "erros")} em{" "}
        {contar(caderno.questoes, "questão", "questões")}.
      </p>
      <Secao id="padroes" titulo="Padrões de erro">
        {caderno.padroes.length === 0 ? (
          <p className="dica">
            Nenhum. Um padrão é o mesmo tipo de erro em 3 conceitos diferentes.
          </p>
        ) : (
          <ul className="enganos">
            {caderno.padroes.map((p) => (
              <li key={p.tipo}>
                <p>{TIPOS_DE_ERRO[p.tipo]}</p>
                <p className="dica">
                  {contar(p.erros, "erro", "erros")} em {p.conceitos.join(", ")}
                </p>
              </li>
            ))}
          </ul>
        )}
      </Secao>
      {caderno.tipos.length > 0 && (
        <Secao id="tipos" titulo="Por tipo">
          <ul className="enganos">
            {caderno.tipos.map((t) => (
              <li key={t.tipo ?? "sem"}>
                <p>
                  {t.tipo === null ? "Sem tipo" : TIPOS_DE_ERRO[t.tipo]}: {t.erros}
                </p>
              </li>
            ))}
          </ul>
        </Secao>
      )}
      {caderno.conceitos.length > 0 && (
        <Secao id="erros-por-conceito" titulo="Onde você mais erra">
          <ul className="enganos">
            {caderno.conceitos.map((c) => (
              <li key={c.conceito_id}>
                <p>{c.nome}</p>
                <p className="dica">
                  {contar(c.erros, "erro", "erros")} em {contar(c.questoes, "questão", "questões")}
                </p>
              </li>
            ))}
          </ul>
        </Secao>
      )}
    </>
  );
}

function Registradas({
  tentativas,
  descartar,
}: {
  tentativas: Tentativa[];
  descartar: (tentativaId: string) => void;
}) {
  const [confirmando, setConfirmando] = useState<string | null>(null);
  const confirmadas = tentativas.filter((t) => t.situacao === "confirmada");
  return (
    <>
      {porAtividade(confirmadas).map((atividade) => (
        <details key={atividade.chave} className="descartados">
          <summary>{atividade.titulo}</summary>
          <ul>
            {atividade.tentativas.map((t) => (
              <li key={t.tentativa_id}>
                <span>
                  {t.questao}. {t.conceito} · {t.acertou ? "acertou" : "errou"}
                </span>
                <button
                  type="button"
                  aria-label={`${
                    confirmando === t.tentativa_id ? "Confirmar descarte" : "Descartar"
                  } da questão ${String(t.questao)}`}
                  onClick={() => {
                    if (confirmando === t.tentativa_id) {
                      setConfirmando(null);
                      descartar(t.tentativa_id);
                    } else {
                      setConfirmando(t.tentativa_id);
                    }
                  }}
                >
                  {confirmando === t.tentativa_id ? "Confirmar?" : "Descartar"}
                </button>
              </li>
            ))}
          </ul>
        </details>
      ))}
    </>
  );
}
