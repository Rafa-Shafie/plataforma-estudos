// A chave que troca entre as partes de uma aba (ADR 0053 e 0054).
export interface Parte {
  nome: string;
  endereco: string;
  atual: boolean;
}

export function Chave({ aba, partes }: { aba: string; partes: Parte[] }) {
  return (
    <nav className="chave" aria-label={`Partes da aba ${aba}`}>
      {partes.map((parte) => (
        <a
          key={parte.endereco}
          href={parte.endereco}
          aria-current={parte.atual ? "page" : undefined}
        >
          {parte.nome}
        </a>
      ))}
    </nav>
  );
}

export function ChaveDeAprender({ parte }: { parte: "fila" | "duvidas" | "cursos" }) {
  return (
    <Chave
      aba="Aprender"
      partes={[
        { nome: "Para estudar", endereco: "#/aprender", atual: parte === "fila" },
        { nome: "Dúvidas", endereco: "#/aprender/duvidas", atual: parte === "duvidas" },
        { nome: "Cursos", endereco: "#/aprender/cursos", atual: parte === "cursos" },
      ]}
    />
  );
}

export function ChaveDeProgresso({ parte }: { parte: "cards" | "erros" }) {
  return (
    <Chave
      aba="Progresso"
      partes={[
        { nome: "Cards", endereco: "#/progresso", atual: parte === "cards" },
        { nome: "Erros", endereco: "#/progresso/erros", atual: parte === "erros" },
      ]}
    />
  );
}
