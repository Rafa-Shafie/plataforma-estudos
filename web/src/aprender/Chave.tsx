// As duas partes da aba Aprender: a fila do que estudar e o diário de dúvidas (ADR 0053).
export function Chave({ parte }: { parte: "fila" | "duvidas" }) {
  return (
    <nav className="chave" aria-label="Partes da aba Aprender">
      <a href="#/aprender" aria-current={parte === "fila" ? "page" : undefined}>
        Para estudar
      </a>
      <a href="#/aprender/duvidas" aria-current={parte === "duvidas" ? "page" : undefined}>
        Dúvidas
      </a>
    </nav>
  );
}
