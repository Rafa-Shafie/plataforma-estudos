// O lembrete diário (ADR 0055): liga neste aparelho, escolhe a hora e testa. Quem decide quando
// avisar é o servidor.
import { useCallback, useEffect, useState } from "react";

import {
  mensagemDe,
  type ApiDeLembrete,
  type AparelhoDoLembrete,
  type EstadoDoLembrete,
} from "../api/cliente";
import { aparelhoDoNavegador, FalhaNoAparelho, type Aparelho } from "./aparelho";

const HORAS = Array.from({ length: 24 }, (_, hora) => hora);

interface Props {
  api: ApiDeLembrete;
  aparelho?: Aparelho;
}

interface Dados {
  estado: EstadoDoLembrete;
  inscricao: AparelhoDoLembrete | null;
}

export function Lembrete({ api, aparelho = aparelhoDoNavegador }: Props) {
  const [dados, setDados] = useState<Dados | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [recado, setRecado] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);

  const carregar = useCallback(async (): Promise<Dados> => {
    const [estado, inscricao] = await Promise.all([
      api.buscarLembrete(),
      aparelho.suportado() ? aparelho.inscricaoAtual() : Promise.resolve(null),
    ]);
    // Reenvia a inscrição do aparelho: se o servidor a perdeu, volta a valer.
    if (inscricao !== null && estado.chave_publica !== null) await api.ligarLembrete(inscricao);
    return { estado, inscricao };
  }, [api, aparelho]);

  useEffect(() => {
    let ignorar = false;
    carregar().then(
      (novos) => {
        if (!ignorar) setDados(novos);
      },
      (falha: unknown) => {
        if (!ignorar) setErro(mensagemDe(falha));
      },
    );
    return () => {
      ignorar = true;
    };
  }, [carregar]);

  function executar(acao: () => Promise<string | null>) {
    setOcupado(true);
    setErro(null);
    setRecado(null);
    // A ação começa já, dentro do toque: o iPhone só pergunta sobre avisos assim.
    void acao()
      .then(async (texto) => {
        setDados(await carregar());
        setRecado(texto);
      })
      .catch((falha: unknown) => {
        setErro(falha instanceof FalhaNoAparelho ? falha.message : mensagemDe(falha));
      })
      .finally(() => {
        setOcupado(false);
      });
  }

  return (
    <main className="revisao lembrete">
      <header className="topo">
        <h1>Lembrete</h1>
      </header>
      <p className="voltar">
        <a href="#/">← Voltar para a revisão</a>
      </p>
      <p className="dica">
        Um aviso por dia, só se houver card para revisar. Mostra a quantidade, nunca o conteúdo.
      </p>

      {erro !== null && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
      {recado !== null && <p role="status">{recado}</p>}
      {dados === null && erro === null && <p role="status">Carregando…</p>}

      {dados !== null && dados.estado.chave_publica === null && (
        <p>O servidor ainda não está preparado para mandar avisos.</p>
      )}

      {dados !== null && dados.estado.chave_publica !== null && (
        <section className="grupo" aria-label="Lembrete diário">
          <label className="hora">
            Avisar às
            <select
              value={dados.estado.hora}
              disabled={ocupado}
              onChange={(e) => {
                const hora = Number(e.target.value);
                executar(async () => {
                  await api.mudarHoraDoLembrete(hora);
                  return `Vou avisar às ${String(hora)}h.`;
                });
              }}
            >
              {HORAS.map((hora) => (
                <option key={hora} value={hora}>
                  {hora}h
                </option>
              ))}
            </select>
          </label>
          <Controles
            chave={dados.estado.chave_publica}
            inscricao={dados.inscricao}
            suportado={aparelho.suportado()}
            ocupado={ocupado}
            aoLigar={(chave) => {
              executar(async () => {
                await api.ligarLembrete(await aparelho.inscrever(chave));
                return "Ligado neste aparelho.";
              });
            }}
            aoTestar={(endereco) => {
              executar(async () =>
                (await api.testarLembrete(endereco))
                  ? "Aviso de teste enviado. Ele chega em alguns segundos."
                  : "O serviço de avisos não aceitou. Desligue e ligue de novo neste aparelho.",
              );
            }}
            aoDesligar={(endereco) => {
              executar(async () => {
                await api.desligarLembrete(endereco);
                await aparelho.cancelar();
                return "Desligado neste aparelho.";
              });
            }}
          />
        </section>
      )}
    </main>
  );
}

interface PropsDosControles {
  chave: string;
  inscricao: AparelhoDoLembrete | null;
  suportado: boolean;
  ocupado: boolean;
  aoLigar: (chave: string) => void;
  aoTestar: (endereco: string) => void;
  aoDesligar: (endereco: string) => void;
}

function Controles({ chave, inscricao, suportado, ocupado, ...acoes }: PropsDosControles) {
  if (!suportado) {
    return (
      <p>
        Este navegador não recebe avisos. No iPhone, abra o Sabiá pelo ícone da tela de início (iOS
        16.4 ou mais novo).
      </p>
    );
  }
  if (inscricao === null) {
    return (
      <div className="acoes">
        <button
          type="button"
          className="principal"
          disabled={ocupado}
          onClick={() => {
            acoes.aoLigar(chave);
          }}
        >
          Ligar neste aparelho
        </button>
      </div>
    );
  }
  return (
    <>
      <p className="dica">Ligado neste aparelho.</p>
      <div className="acoes">
        <button
          type="button"
          disabled={ocupado}
          onClick={() => {
            acoes.aoTestar(inscricao.endereco);
          }}
        >
          Mandar aviso de teste
        </button>
        <button
          type="button"
          disabled={ocupado}
          onClick={() => {
            acoes.aoDesligar(inscricao.endereco);
          }}
        >
          Desligar neste aparelho
        </button>
      </div>
    </>
  );
}
