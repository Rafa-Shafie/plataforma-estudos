// A retrospectiva do ano (ADR 0049): o ano que termina, visto de uma vez. Aparece de 15/12 a
// 15/01. As contas vêm do servidor; a tela só mostra.
import { useEffect, useState } from "react";

import {
  mensagemDe,
  type ApiDeProgresso,
  type AreaMedida,
  type Retrospectiva as Dados,
} from "../api/cliente";
import { Barras } from "./Barras";
import { GRAUS, Medida, NotasDadas, Secao, contar, diaEMes } from "./pecas";

const MESES = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];

type Carga =
  { fase: "carregando" } | { fase: "pronta"; dados: Dados } | { fase: "falha"; mensagem: string };

export function Retrospectiva({ api }: { api: ApiDeProgresso }) {
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });

  useEffect(() => {
    let ignorar = false;
    api.buscarRetrospectiva().then(
      (dados) => {
        if (!ignorar) setCarga({ fase: "pronta", dados });
      },
      (falha: unknown) => {
        if (!ignorar) setCarga({ fase: "falha", mensagem: mensagemDe(falha) });
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api]);

  return (
    <main className="aprovacao">
      <p className="voltar">
        <a href="#/progresso">← Progresso</a>
      </p>
      <header className="topo">
        <h1>
          {carga.fase === "pronta" ? `Retrospectiva ${String(carga.dados.ano)}` : "Retrospectiva"}
        </h1>
      </header>
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {carga.fase === "pronta" && <DoAno dados={carga.dados} />}
    </main>
  );
}

function DoAno({ dados }: { dados: Dados }) {
  return (
    <>
      {!dados.em_epoca && (
        <p className="dica">
          A retrospectiva completa aparece de 15/12 a 15/01. Isto é o ano até agora.
        </p>
      )}
      {dados.volume.respostas === 0 ? (
        <p className="dica">Nada respondido em {dados.ano}.</p>
      ) : (
        <>
          <Totais dados={dados} />
          <MesAMes meses={dados.meses} />
          <Secao id="como-foi" titulo="Como foi o ano">
            <ul className="medidas">
              <Medida nome="Acerto na primeira resposta do dia" medido={dados.geral} />
            </ul>
            <NotasDadas notas={dados.notas} />
            <p className="dica">As notas contam todas as respostas, repetições incluídas.</p>
          </Secao>
          <Areas
            id="melhor"
            titulo="Onde foi melhor"
            areas={dados.onde_foi_melhor}
            vazio="Nenhuma área chegou a “bem” com 5 respostas."
          />
          <Areas
            id="atencao"
            titulo="Onde pede atenção"
            areas={dados.pede_atencao}
            vazio="Nenhuma área ficou em “mal” ou “mais ou menos” com 5 respostas."
          />
          <Secao id="confianca" titulo="A confiança no ano">
            <p className="dica">Quanto você acertou em cada grau que marcou.</p>
            <ul className="medidas">
              {dados.confianca.map((c) => (
                <Medida
                  key={c.confianca}
                  nome={GRAUS[c.confianca]}
                  medido={c.aproveitamento}
                  semJulgar
                />
              ))}
            </ul>
            <p>Achava que sabia e errou: {dados.achava_que_sabia}</p>
            <p>Achava que não e acertou: {dados.achava_que_nao}</p>
          </Secao>
        </>
      )}
    </>
  );
}

function Totais({ dados }: { dados: Dados }) {
  const quadros = [
    ["Respostas", dados.volume.respostas, null],
    ["Cards diferentes", dados.volume.cards, null],
    ["Cards novos", dados.volume.novos, null],
    [
      "Dias com revisão",
      dados.dias_com_revisao,
      dados.primeiro_dia !== null && dados.ultimo_dia !== null
        ? `de ${diaEMes(dados.primeiro_dia)} a ${diaEMes(dados.ultimo_dia)}`
        : null,
    ],
  ] as const;
  return (
    <div className="volumes">
      {quadros.map(([nome, valor, detalhe]) => (
        <div key={nome} className="volume" role="group" aria-label={nome}>
          <h2>{nome}</h2>
          <span className="grande">{valor}</span>
          {detalhe !== null && <p>{detalhe}</p>}
        </div>
      ))}
    </div>
  );
}

function MesAMes({ meses }: { meses: Dados["meses"] }) {
  const barras = meses.map((m) => {
    const nome = MESES[m.mes - 1] ?? "";
    return {
      chave: String(m.mes),
      legenda: `${nome}: ${contar(m.respostas, "resposta", "respostas")}, ${contar(m.cards, "card", "cards")}`,
      valor: m.respostas,
      rotulo: nome.charAt(0).toUpperCase(),
    };
  });
  return (
    <Secao id="mes-a-mes" titulo="Mês a mês">
      <Barras barras={barras} rotuloEmCada />
    </Secao>
  );
}

function Areas({
  id,
  titulo,
  areas,
  vazio,
}: {
  id: string;
  titulo: string;
  areas: AreaMedida[];
  vazio: string;
}) {
  return (
    <Secao id={id} titulo={titulo}>
      {areas.length === 0 ? (
        <p className="dica">{vazio}</p>
      ) : (
        <ul className="medidas">
          {areas.map((a) => (
            <Medida key={a.area ?? ""} nome={a.area ?? "Sem área"} medido={a.aproveitamento} />
          ))}
        </ul>
      )}
    </Secao>
  );
}
