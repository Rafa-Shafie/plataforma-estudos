import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";

import { criarApi, type Api } from "./api/cliente";
import { Aprender } from "./aprender/Aprender";
import { Cursos } from "./aprender/Cursos";
import { Duvidas } from "./aprender/Duvidas";
import { Aprovacao } from "./aprovacao/Aprovacao";
import { Conceitos } from "./conceitos/Conceitos";
import { Espacos } from "./espacos/Espacos";
import {
  areaEDoEspaco,
  escolherEspaco,
  espacoGuardado,
  guardarEspaco,
  useEspacos,
} from "./espacos/divisao";
import { Seletor } from "./espacos/Seletor";
import { Icone, type NomeDoIcone } from "./Icones";
import { guardarTema, temaDoAparelho, temaGuardado, type Tema } from "./tema";
import { Lembrete } from "./lembrete/Lembrete";
import { Manual } from "./manual/Manual";
import { contarEspera, type Espera } from "./aprovacao/formulario";
import { Erros } from "./progresso/Erros";
import { Progresso } from "./progresso/Progresso";
import { Retrospectiva } from "./progresso/Retrospectiva";
import { Revisao } from "./revisao/Revisao";

const apiDoServidor = criarApi();

type Tela =
  | "revisar"
  | "aprender"
  | "conceitos"
  | "aprovar"
  | "progresso"
  | "manual"
  | "lembrete"
  | "espacos";

// A tela fica no endereço (#/aprovar): voltar do navegador e atalho na tela inicial funcionam.
function telaDoEndereco(endereco: string): Tela {
  const [, tela] = endereco.split("/");
  if (tela === "aprender" || tela === "conceitos" || tela === "aprovar") return tela;
  if (tela === "progresso" || tela === "manual" || tela === "lembrete") return tela;
  if (tela === "espacos") return tela;
  return "revisar";
}

export function App({ api = apiDoServidor }: { api?: Api }) {
  const [endereco, setEndereco] = useState(() => window.location.hash);
  const tela = telaDoEndereco(endereco);
  const conceitoId = endereco.split("/")[2] ?? null;
  // Muda quando nasce um card, para o contador da aba Aprovar não ficar para trás.
  const [criados, setCriados] = useState(0);
  const [espera, setEspera] = useState<Espera | null>(null);
  const { espacos, recarregar: recarregarEspacos } = useEspacos(api, `${tela}:${String(criados)}`);
  const [escolhido, setEscolhido] = useState(espacoGuardado);
  const atual = espacos === null ? undefined : escolherEspaco(espacos, escolhido);
  const doEspaco = useCallback(
    (area: string | null) =>
      espacos === null || atual === undefined || areaEDoEspaco(espacos, atual, area),
    [espacos, atual],
  );
  // Os outros espaços aparecem no seletor: nada fica esperando escondido (ADR 0064).
  const paraAprovar = useMemo(() => {
    if (espera === null || espacos === null) return new Map<string, number>();
    return new Map(
      espacos.map((e) => [e.id, contarEspera(espera, (area) => areaEDoEspaco(espacos, e, area))]),
    );
  }, [espera, espacos]);
  const pendentes = espera === null || espacos === null ? null : contarEspera(espera, doEspaco);
  // Uma decisão pode criar, mover ou descartar conceito: as áreas dos espaços mudam junto.
  const aoCarregarAprovacao = useCallback(
    (nova: Espera) => {
      setEspera(nova);
      recarregarEspacos();
    },
    [recarregarEspacos],
  );
  const [tema, setTema] = useState<Tema>(() => temaGuardado() ?? temaDoAparelho());
  const outroTema: Tema = tema === "escuro" ? "claro" : "escuro";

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
    Promise.all([
      api.listarPropostas(),
      api.buscarTentativas(),
      api.buscarAutomacao(),
      api.listarConceitos(),
    ]).then(
      ([propostas, tentativas, automacao, conceitos]) => {
        if (!ignorar) {
          setEspera({ propostas, tentativas, conceitos, automatica: automacao.ligada });
        }
      },
      () => {
        if (!ignorar) setEspera(null);
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, tela, criados]);

  const seletor = espacos !== null && atual !== undefined && (
    <Seletor
      espacos={espacos}
      atual={atual}
      paraAprovar={paraAprovar}
      aoEscolher={(espacoId) => {
        guardarEspaco(espacoId);
        setEscolhido(espacoId);
      }}
    />
  );
  // Sem saber o espaço, a tela carregaria a sessão errada e trocaria em seguida.
  const porEspaco = tela === "revisar" || tela === "conceitos" || tela === "aprovar";
  const esperandoEspacos = espacos === null && (porEspaco || tela === "espacos");

  // Estas ainda não separam por espaço (ADR 0064): diz isso em vez de deixar supor.
  const mostraTudo = (tela === "aprender" || tela === "progresso") && (espacos?.length ?? 0) > 1;

  const aba = (
    destino: string,
    nome: string,
    icone: NomeDoIcone,
    atual: boolean,
    extra?: ReactNode,
  ) => (
    <a href={destino} aria-current={atual ? "page" : undefined}>
      <span className="icone">
        <Icone nome={icone} />
      </span>
      {nome}
      {extra}
    </a>
  );

  return (
    <>
      <div className="topo-do-app">
        <img src="/passaro.svg" alt="" />
        <button
          type="button"
          className="trocar-tema"
          aria-label={outroTema === "claro" ? "Modo claro" : "Modo escuro"}
          onClick={() => {
            guardarTema(outroTema);
            setTema(outroTema);
          }}
        >
          <Icone nome={outroTema === "claro" ? "sol" : "lua"} />
        </button>
        <a
          href="#/manual"
          className="ajuda"
          aria-label="Manual"
          aria-current={tela === "manual" ? "page" : undefined}
        >
          <Icone nome="ajuda" />
        </a>
      </div>
      <nav className="abas" aria-label="Telas">
        {aba("#/", "Revisar", "revisar", tela === "revisar" || tela === "lembrete")}
        {aba("#/aprender", "Aprender", "aprender", tela === "aprender")}
        {aba("#/conceitos", "Conceitos", "conceitos", tela === "conceitos")}
        {aba(
          "#/aprovar",
          "Aprovar",
          "aprovar",
          tela === "aprovar",
          pendentes !== null && pendentes > 0 && (
            <span className="contador" aria-label={`${String(pendentes)} esperando`}>
              {pendentes}
            </span>
          ),
        )}
        {aba("#/progresso", "Progresso", "progresso", tela === "progresso")}
      </nav>
      {pendentes !== null && pendentes > 0 && (
        <aside className="esperando" aria-label="Esperando você">
          <h2>Esperando você</h2>
          <p>
            <a href="#/aprovar">{descreverPendentes(pendentes)}</a>
          </p>
        </aside>
      )}
      {mostraTudo && <p className="dica de-todos">Aqui aparece tudo, de todos os espaços.</p>}
      {esperandoEspacos && (
        <main>
          <p role="status">Carregando…</p>
        </main>
      )}
      {espacos !== null && tela === "revisar" && (
        <Revisao
          key={atual?.id ?? "todos"}
          api={api}
          espacoId={atual?.id}
          seletor={seletor}
          aoAcabar={recarregarEspacos}
        />
      )}
      {espacos !== null && tela === "espacos" && (
        <Espacos api={api} espacos={espacos} aoMudar={recarregarEspacos} />
      )}
      {tela === "lembrete" && <Lembrete api={api} />}
      {tela === "aprender" &&
        (conceitoId === "duvidas" ? (
          <Duvidas api={api} />
        ) : conceitoId === "cursos" ? (
          <Cursos api={api} />
        ) : (
          <Aprender api={api} />
        ))}
      {espacos !== null && tela === "conceitos" && (
        <Conceitos
          doEspaco={doEspaco}
          seletor={seletor}
          api={api}
          conceitoId={conceitoId}
          aoCriarCard={() => {
            setCriados((antes) => antes + 1);
          }}
        />
      )}
      {espacos !== null && tela === "aprovar" && (
        <Aprovacao
          key={atual?.id ?? "todos"}
          api={api}
          aoCarregar={aoCarregarAprovacao}
          doEspaco={doEspaco}
          areaSugerida={
            atual === undefined || atual.padrao ? "" : (atual.areas[0]?.area ?? atual.nome)
          }
          seletor={seletor}
        />
      )}
      {tela === "manual" && <Manual />}
      {tela === "progresso" && conceitoId === "retrospectiva" && <Retrospectiva api={api} />}
      {tela === "progresso" && conceitoId === "erros" && <Erros api={api} />}
      {tela === "progresso" && conceitoId !== "retrospectiva" && conceitoId !== "erros" && (
        <Progresso api={api} />
      )}
    </>
  );
}

const descreverPendentes = (n: number): string =>
  n === 1 ? "1 card para aprovar" : `${String(n)} cards para aprovar`;
