// A aba Progresso (ADR 0049): quanto foi revisado e como foi. Todas as contas vêm do servidor;
// a tela só escolhe o período e mostra.
import { useEffect, useState, type ReactNode } from "react";

import {
  mensagemDe,
  type ApiDeProgresso,
  type Aproveitamento,
  type Confianca,
  type Enganos,
  type Faixa,
  type Nota,
  type Progresso as Dados,
  type Recorte,
} from "../api/cliente";

const RECORTES: [Recorte, string][] = [
  ["hoje", "Hoje"],
  ["semana", "Semana"],
  ["mes", "Mês"],
  ["ano", "Ano"],
  ["tudo", "Tudo"],
];

const FAIXAS: Record<Faixa, string> = {
  bem: "Bem",
  mais_ou_menos: "Mais ou menos",
  mal: "Mal",
  dados_insuficientes: "Dados insuficientes",
};

const GRAUS: Record<Confianca, string> = {
  chutando: "Chutando",
  talvez: "Talvez",
  seguro: "Seguro",
  certeza: "Certeza",
};

const NOTAS: [Nota, string][] = [
  ["errei", "Errei"],
  ["dificil", "Difícil"],
  ["bom", "Bom"],
  ["facil", "Fácil"],
];

type Carga =
  { fase: "carregando" } | { fase: "pronta"; dados: Dados } | { fase: "falha"; mensagem: string };

/** "2026-12-14" vira "14/12", sem passar por fuso. */
function diaEMes(data: string): string {
  const [, mes = "", dia = ""] = data.split("-");
  return `${dia}/${mes}`;
}

function contar(quantos: number, um: string, varios: string): string {
  return `${String(quantos)} ${quantos === 1 ? um : varios}`;
}

export function Progresso({ api }: { api: ApiDeProgresso }) {
  const [recorte, setRecorte] = useState<Recorte>("mes");
  // Enquanto o período novo não chega, o anterior continua na tela.
  const [carga, setCarga] = useState<Carga>({ fase: "carregando" });

  useEffect(() => {
    let ignorar = false;
    api.buscarProgresso(recorte).then(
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
  }, [api, recorte]);

  return (
    <main className="aprovacao">
      <header className="topo">
        <h1>Progresso</h1>
      </header>
      {carga.fase === "carregando" && <p className="dica">Carregando…</p>}
      {carga.fase === "falha" && (
        <p role="alert" className="erro">
          {carga.mensagem}
        </p>
      )}
      {carga.fase === "pronta" && (
        <>
          <Volumes dados={carga.dados} />
          <UltimosDias dias={carga.dados.ultimos_dias} />
          <div className="recortes" role="group" aria-label="Período">
            {RECORTES.map(([valor, nome]) => (
              <button
                key={valor}
                type="button"
                aria-pressed={recorte === valor}
                onClick={() => {
                  setRecorte(valor);
                }}
              >
                {nome}
              </button>
            ))}
          </div>
          <ComoFoi dados={carga.dados} />
        </>
      )}
    </main>
  );
}

function Volumes({ dados }: { dados: Dados }) {
  const { hoje, semana, mes, ano } = dados.volumes;
  const quadros = [
    ["Hoje", hoje, `${String(hoje.novos)} de ${String(dados.meta_de_novos)} novos`],
    ["Semana", semana, contar(semana.novos, "novo", "novos")],
    ["Mês", mes, contar(mes.novos, "novo", "novos")],
    ["Ano", ano, contar(ano.novos, "novo", "novos")],
  ] as const;
  return (
    <div className="volumes">
      {quadros.map(([nome, volume, novos]) => (
        <div key={nome} className="volume" role="group" aria-label={nome}>
          <h2>{nome}</h2>
          <p>
            <span className="grande">{volume.respostas}</span>{" "}
            {volume.respostas === 1 ? "resposta" : "respostas"}
          </p>
          <p>
            {contar(volume.cards, "card", "cards")} · {novos}
          </p>
        </div>
      ))}
    </div>
  );
}

function UltimosDias({ dias }: { dias: Dados["ultimos_dias"] }) {
  const [escolhido, setEscolhido] = useState<string | null>(null);
  const primeiro = dias[0];
  const ultimo = dias[dias.length - 1];
  const atual = dias.find((d) => d.dia === escolhido) ?? ultimo;
  const maior = Math.max(1, ...dias.map((d) => d.respostas));
  const legenda = (d: (typeof dias)[number]) =>
    `${diaEMes(d.dia)}: ${contar(d.respostas, "resposta", "respostas")}, ${contar(d.cards, "card", "cards")}`;
  return (
    <Secao id="ultimos-dias" titulo="Respostas por dia">
      <div className="barras">
        {dias.map((d) => (
          <button
            key={d.dia}
            type="button"
            aria-label={legenda(d)}
            aria-pressed={atual?.dia === d.dia}
            title={legenda(d)}
            onClick={() => {
              setEscolhido(d.dia);
            }}
          >
            <span style={{ height: `${String((d.respostas / maior) * 100)}%` }} />
          </button>
        ))}
      </div>
      <div className="eixo" aria-hidden="true">
        <span>{primeiro && diaEMes(primeiro.dia)}</span>
        <span>{ultimo && ultimo !== primeiro && diaEMes(ultimo.dia)}</span>
      </div>
      {atual && <p className="dica">{legenda(atual)}</p>}
    </Secao>
  );
}

function ComoFoi({ dados }: { dados: Dados }) {
  if (dados.geral.respostas === 0) {
    return <p className="dica">Nada respondido neste período.</p>;
  }
  return (
    <>
      <Secao id="geral" titulo="Como foi">
        <ul className="medidas">
          <Medida nome="Acerto na primeira resposta do dia" medido={dados.geral} />
        </ul>
        <dl className="notas-dadas">
          {NOTAS.map(([nota, nome]) => (
            <div key={nota}>
              <dt>{nome}</dt>
              <dd>{dados.notas[nota]}</dd>
            </div>
          ))}
        </dl>
        <p className="dica">As notas contam todas as respostas, repetições incluídas.</p>
      </Secao>
      <Secao id="areas" titulo="Por área">
        <ul className="medidas">
          {dados.areas.map((a) => (
            <Medida key={a.area ?? ""} nome={a.area ?? "Sem área"} medido={a.aproveitamento} />
          ))}
        </ul>
      </Secao>
      <Secao id="conceitos" titulo="Por conceito">
        <ul className="medidas">
          {dados.conceitos.map((c) => (
            <Medida key={c.conceito_id} nome={c.nome} medido={c.aproveitamento} />
          ))}
        </ul>
      </Secao>
      <Secao id="confianca" titulo="Confiança">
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
        {dados.sem_confianca > 0 && <p className="dica">{dados.sem_confianca} sem marca.</p>}
      </Secao>
      <ListaDeEnganos
        id="achava-que-sabia"
        titulo="Achava que sabia"
        explicacao="Marcou Seguro ou Certeza e errou."
        enganos={dados.achava_que_sabia}
      />
      <ListaDeEnganos
        id="achava-que-nao"
        titulo="Achava que não"
        explicacao="Marcou Chutando e acertou."
        enganos={dados.achava_que_nao}
      />
    </>
  );
}

function Secao({ id, titulo, children }: { id: string; titulo: string; children: ReactNode }) {
  return (
    <section className="grupo" aria-labelledby={id}>
      <h2 id={id} className="titulo-da-secao">
        {titulo}
      </h2>
      {children}
    </section>
  );
}

/** Com `semJulgar`, só avisa quando há pouco dado: nos graus de confiança não há bem nem mal. */
function Medida({
  nome,
  medido,
  semJulgar = false,
}: {
  nome: string;
  medido: Aproveitamento;
  semJulgar?: boolean;
}) {
  const comFaixa = !semJulgar || medido.faixa === "dados_insuficientes";
  const contagem = `${String(medido.acertos)} de ${String(medido.respostas)}`;
  return (
    <li>
      <span>{nome}</span>
      <span className={`faixa faixa-${medido.faixa}`}>{comFaixa && FAIXAS[medido.faixa]}</span>
      <span className="numeros">
        {medido.percentual === null ? contagem : `${String(medido.percentual)}% · ${contagem}`}
      </span>
    </li>
  );
}

function ListaDeEnganos({
  id,
  titulo,
  explicacao,
  enganos,
}: {
  id: string;
  titulo: string;
  explicacao: string;
  enganos: Enganos;
}) {
  return (
    <Secao id={id} titulo={`${titulo} (${String(enganos.total)})`}>
      <p className="dica">{explicacao}</p>
      {enganos.total === 0 ? (
        <p className="dica">Nenhum neste período.</p>
      ) : (
        <ul className="enganos">
          {enganos.itens.map((e) => (
            <li key={`${e.card_id}-${e.dia}`}>
              <p>{e.frente}</p>
              <p className="dica">
                {e.conceito} · {diaEMes(e.dia)} · {GRAUS[e.confianca]}
              </p>
            </li>
          ))}
        </ul>
      )}
      {enganos.total > enganos.itens.length && (
        <p className="dica">Mostrando os {enganos.itens.length} mais recentes.</p>
      )}
    </Secao>
  );
}
