import { useEffect, useState } from "react";

import { criarApi, type Api } from "./api/cliente";
import { Aprender } from "./aprender/Aprender";
import { Aprovacao } from "./aprovacao/Aprovacao";
import { contarPendentes } from "./aprovacao/formulario";
import { Revisao } from "./revisao/Revisao";

const apiDoServidor = criarApi();

type Tela = "revisar" | "aprender" | "aprovar";

// A tela fica no endereço (#/aprovar): voltar do navegador e atalho na tela inicial funcionam.
function telaDoEndereco(): Tela {
  if (window.location.hash === "#/aprender") return "aprender";
  return window.location.hash === "#/aprovar" ? "aprovar" : "revisar";
}

export function App({ api = apiDoServidor }: { api?: Api }) {
  const [tela, setTela] = useState<Tela>(telaDoEndereco);
  const [pendentes, setPendentes] = useState<number | null>(null);

  useEffect(() => {
    function aoMudarEndereco() {
      setTela(telaDoEndereco());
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
    api.listarPropostas().then(
      (propostas) => {
        if (!ignorar) setPendentes(contarPendentes(propostas));
      },
      () => {
        if (!ignorar) setPendentes(null);
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, tela]);

  return (
    <>
      <nav className="abas" aria-label="Telas">
        <a href="#/" aria-current={tela === "revisar" ? "page" : undefined}>
          Revisar
        </a>
        <a href="#/aprender" aria-current={tela === "aprender" ? "page" : undefined}>
          Aprender
        </a>
        <a href="#/aprovar" aria-current={tela === "aprovar" ? "page" : undefined}>
          Aprovar
          {pendentes !== null && pendentes > 0 && (
            <span className="contador" aria-label={`${String(pendentes)} esperando`}>
              {pendentes}
            </span>
          )}
        </a>
      </nav>
      {tela === "revisar" && <Revisao api={api} />}
      {tela === "aprender" && <Aprender api={api} />}
      {tela === "aprovar" && <Aprovacao api={api} aoMudarPendentes={setPendentes} />}
    </>
  );
}
