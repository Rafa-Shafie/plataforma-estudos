// O manual: o que pedir aos assistentes e o que cada tela faz. Só texto; nada aqui chama a API.
import { useState } from "react";

import { GRUPOS_DE_FERRAMENTAS, NUNCA, TELAS, TEXTO_DAS_INSTRUCOES } from "./conteudo";

export function Manual() {
  return (
    <main className="aprovacao manual">
      <header className="topo">
        <h1>Manual</h1>
      </header>
      <p className="dica">
        O que dá para pedir ao ChatGPT ou ao Claude com o conector do Sabiá, e o que cada tela faz.
      </p>

      {GRUPOS_DE_FERRAMENTAS.map((grupo, i) => (
        <section key={grupo.titulo} className="grupo" aria-labelledby={`manual-${String(i)}`}>
          <h2 id={`manual-${String(i)}`} className="titulo-da-secao">
            {grupo.titulo}
          </h2>
          {grupo.ferramentas.map((ferramenta) => (
            <details key={ferramenta.nome}>
              <summary>{ferramenta.titulo}</summary>
              <p className="dica">Diga, por exemplo:</p>
              <ul>
                {ferramenta.peca.map((frase) => (
                  <li key={frase}>“{frase}”</li>
                ))}
              </ul>
              <p>{ferramenta.acontece}</p>
              <p className="dica">
                Ferramenta: <code>{ferramenta.nome}</code>
              </p>
            </details>
          ))}
        </section>
      ))}

      <section className="grupo" aria-labelledby="manual-nunca">
        <h2 id="manual-nunca" className="titulo-da-secao">
          O que o assistente nunca faz
        </h2>
        <ul>
          {NUNCA.map((frase) => (
            <li key={frase}>{frase}</li>
          ))}
        </ul>
      </section>

      <Instrucoes />

      <section className="grupo" aria-labelledby="manual-telas">
        <h2 id="manual-telas" className="titulo-da-secao">
          No app
        </h2>
        {TELAS.map((tela) => (
          <details key={tela.nome}>
            <summary>{tela.nome}</summary>
            <ul>
              {tela.faz.map((frase) => (
                <li key={frase}>{frase}</li>
              ))}
            </ul>
          </details>
        ))}
      </section>
    </main>
  );
}

function Instrucoes() {
  const [aviso, setAviso] = useState<string | null>(null);
  const copiar = () => {
    navigator.clipboard.writeText(TEXTO_DAS_INSTRUCOES).then(
      () => {
        setAviso("Copiado.");
      },
      () => {
        setAviso("Não consegui copiar. Selecione o texto e copie à mão.");
      },
    );
  };
  return (
    <section className="grupo" aria-labelledby="manual-conector">
      <h2 id="manual-conector" className="titulo-da-secao">
        Preparar o assistente
      </h2>
      <p className="dica">
        Cole nas instruções de cada projeto do ChatGPT ou do Claude. Se uma ferramenta nova não
        aparecer, atualize o conector (ou remova e adicione de novo) e abra uma conversa nova.
      </p>
      <p className="porque">{TEXTO_DAS_INSTRUCOES}</p>
      <div className="acoes">
        <button type="button" onClick={copiar}>
          Copiar texto
        </button>
      </div>
      {aviso !== null && (
        <p role="status" className="dica">
          {aviso}
        </p>
      )}
    </section>
  );
}
