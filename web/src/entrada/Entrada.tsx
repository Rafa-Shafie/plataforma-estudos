// A tela de início, depois do login do Cloudflare (ADR 0063). Não é login: quem confere a
// identidade é o Access, antes de a página chegar.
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

export function Entrada({ children }: { children: ReactNode }) {
  const [entrou, setEntrou] = useState(jaEntrou);
  if (entrou) return children;

  return (
    <div className="entrada">
      <header className="entrada-marca">
        <img src="/favicon.svg" alt="" />
        <h1>Sabiá</h1>
        <p>A revisão do dia.</p>
      </header>
      <main className="entrada-convite">
        <div>
          <h2>Bem-vindo de volta</h2>
          <p>Os seus cards estão esperando.</p>
          <button
            type="button"
            onClick={() => {
              guardarEntrada();
              setEntrou(true);
            }}
          >
            Entrar
          </button>
        </div>
      </main>
    </div>
  );
}
