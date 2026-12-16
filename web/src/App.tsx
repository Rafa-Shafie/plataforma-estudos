import { useEffect, useState } from "react";

import { criarApi, type Api } from "./api/cliente";
import { Aprender } from "./aprender/Aprender";
import { Duvidas } from "./aprender/Duvidas";
import { Aprovacao } from "./aprovacao/Aprovacao";
import { Conceitos } from "./conceitos/Conceitos";
import { Lembrete } from "./lembrete/Lembrete";
import { Manual } from "./manual/Manual";
import { contarPendentes, contarResultados } from "./aprovacao/formulario";
import { Erros } from "./progresso/Erros";
import { Progresso } from "./progresso/Progresso";
import { Retrospectiva } from "./progresso/Retrospectiva";
import { Revisao } from "./revisao/Revisao";

const apiDoServidor = criarApi();

type Tela = "revisar" | "aprender" | "conceitos" | "aprovar" | "progresso" | "manual" | "lembrete";

// A tela fica no endereço (#/aprovar): voltar do navegador e atalho na tela inicial funcionam.
function telaDoEndereco(endereco: string): Tela {
  const [, tela] = endereco.split("/");
  if (tela === "aprender" || tela === "conceitos" || tela === "aprovar") return tela;
  if (tela === "progresso" || tela === "manual" || tela === "lembrete") return tela;
  return "revisar";
}

export function App({ api = apiDoServidor }: { api?: Api }) {
  const [endereco, setEndereco] = useState(() => window.location.hash);
  const tela = telaDoEndereco(endereco);
  const conceitoId = endereco.split("/")[2] ?? null;
  // Muda quando nasce um card, para o contador da aba Aprovar não ficar para trás.
  const [criados, setCriados] = useState(0);
  const [pendentes, setPendentes] = useState<number | null>(null);

  useEffect(() => {
    function aoMudarEndereco() {
      setEndereco(window.location.hash);
    }
    window.addEventListener("hashchange", aoMudarEndereco);
    return () => {
      window.removeEventListener("hashchange", aoMudarEndereco);
    };
  }, []);

  // Fora da aprovação, o contador da aba vem daqui; nela, a própria tela avisa a cada mudança.
  useEffect(() => {
    if (tela === "aprovar") return;
    let ignorar = false;
    Promise.all([api.listarPropostas(), api.buscarTentativas()]).then(
      ([propostas, tentativas]) => {
        if (!ignorar) setPendentes(contarPendentes(propostas) + contarResultados(tentativas));
      },
      () => {
        if (!ignorar) setPendentes(null);
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, tela, criados]);

  return (
    <>
      <nav className="abas" aria-label="Telas">
        <a href="#/" aria-current={tela === "revisar" || tela === "lembrete" ? "page" : undefined}>
          Revisar
        </a>
        <a href="#/aprender" aria-current={tela === "aprender" ? "page" : undefined}>
          Aprender
        </a>
        <a href="#/conceitos" aria-current={tela === "conceitos" ? "page" : undefined}>
          Conceitos
        </a>
        <a href="#/aprovar" aria-current={tela === "aprovar" ? "page" : undefined}>
          Aprovar
          {pendentes !== null && pendentes > 0 && (
            <span className="contador" aria-label={`${String(pendentes)} esperando`}>
              {pendentes}
            </span>
          )}
        </a>
        <a href="#/progresso" aria-current={tela === "progresso" ? "page" : undefined}>
          Progresso
        </a>
        <a
          href="#/manual"
          className="ajuda"
          aria-label="Manual"
          aria-current={tela === "manual" ? "page" : undefined}
        >
          ?
        </a>
      </nav>
      {tela === "revisar" && <Revisao api={api} />}
      {tela === "lembrete" && <Lembrete api={api} />}
      {tela === "aprender" &&
        (conceitoId === "duvidas" ? <Duvidas api={api} /> : <Aprender api={api} />)}
      {tela === "conceitos" && (
        <Conceitos
          api={api}
          conceitoId={conceitoId}
          aoCriarCard={() => {
            setCriados((antes) => antes + 1);
          }}
        />
      )}
      {tela === "aprovar" && <Aprovacao api={api} aoMudarPendentes={setPendentes} />}
      {tela === "manual" && <Manual />}
      {tela === "progresso" && conceitoId === "retrospectiva" && <Retrospectiva api={api} />}
      {tela === "progresso" && conceitoId === "erros" && <Erros api={api} />}
      {tela === "progresso" && conceitoId !== "retrospectiva" && conceitoId !== "erros" && (
        <Progresso api={api} />
      )}
    </>
  );
}
