// A tela de início, depois do login do Cloudflare (ADR 0063). Não é login: quem confere a
// identidade é o Access, antes de a página chegar.
// Na demonstração (ADR 0067) não há login, e a tela diz isso a quem veio conhecer.
import { useState, type ReactNode } from "react";

// sessionStorage: a tela volta quando o app é aberto de novo, e não a cada recarga.
const CHAVE = "sabia.entrou";

function jaEntrou(): boolean {
  try {
    return sessionStorage.getItem(CHAVE) === "sim";
  } catch {
    return false;
  }
}

function guardarEntrada(): void {
  try {
    sessionStorage.setItem(CHAVE, "sim");
  } catch {
    // Sem armazenamento (aba privada): a tela volta na próxima recarga.
  }
}

const CONVITE = {
  titulo: "Bem-vindo de volta",
  texto: "Os seus cards estão esperando.",
  botao: "Entrar",
};

const CONVITE_DA_DEMONSTRACAO = {
  titulo: "Conheça o Sabiá",
  texto: "Demonstração com dados inventados. Não precisa de login, e nada fica guardado.",
  botao: "Entrar sem login",
};

export function Entrada({ children }: { children: ReactNode }) {
  const [entrou, setEntrou] = useState(jaEntrou);
  if (entrou) return children;

  // Só a receita da demonstração liga isto, na hora de compilar.
  const convite = import.meta.env.VITE_DEMONSTRACAO === "sim" ? CONVITE_DA_DEMONSTRACAO : CONVITE;

  return (
    <div className="entrada">
      <header className="entrada-marca">
        <img src="/favicon.svg" alt="" />
        <h1>Sabiá</h1>
        <p>A revisão do dia.</p>
      </header>
      <main className="entrada-convite">
        <div>
          <h2>{convite.titulo}</h2>
          <p>{convite.texto}</p>
          <button
            type="button"
            onClick={() => {
              guardarEntrada();
              setEntrou(true);
            }}
          >
            {convite.botao}
          </button>
        </div>
      </main>
    </div>
  );
}
