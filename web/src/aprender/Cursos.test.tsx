import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ApiFalsa, umCurso } from "../teste/apiFalsa";
import { Cursos } from "./Cursos";

function com(...cursos: ReturnType<typeof umCurso>[]) {
  const api = new ApiFalsa([]);
  api.cursos = cursos;
  return api;
}

describe("Cursos", () => {
  it("cria um curso com o nível que ele quer alcançar", async () => {
    const api = com();
    const usuario = userEvent.setup();
    render(<Cursos api={api} />);
    expect(await screen.findByText(/Nenhum curso ainda/)).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: "Novo curso" }));
    await usuario.type(screen.getByLabelText("Nome"), "Redes");
    await usuario.selectOptions(screen.getByLabelText("Origem"), "autoral");
    await usuario.selectOptions(screen.getByLabelText("Nível que quero alcançar"), "avancado");
    await usuario.click(screen.getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual(["criarCurso:Redes:autoral:avancado:false"]);
  });

  it("mostra os módulos presentes e adiciona, remove e restaura", async () => {
    const api = com(
      umCurso("c1", {
        nome: "Redes",
        codigo: "DGT0284",
        nivel_alvo: "avancado",
        modulos: [
          { id: "m1", nome: "Transporte", removido: false, materiais: [], conceito_ids: [] },
          { id: "m2", nome: "Antigo", removido: true, materiais: [], conceito_ids: [] },
        ],
      }),
    );
    const usuario = userEvent.setup();
    render(<Cursos api={api} />);

    const redes = await screen.findByRole("article", { name: "Redes" });
    expect(within(redes).getByText("Faculdade · DGT0284 · Meta: Avançado")).toBeInTheDocument();
    await usuario.type(within(redes).getByLabelText("Novo módulo"), "Aplicação");
    await usuario.click(within(redes).getByRole("button", { name: "Adicionar módulo" }));
    await usuario.click(within(redes).getByRole("button", { name: "Remover Transporte" }));
    await usuario.click(within(redes).getByRole("button", { name: "Restaurar Antigo" }));

    expect(api.acoes).toEqual([
      "adicionarModulo:c1:Aplicação",
      "removerModulo:c1:m1",
      "restaurarModulo:c1:m2",
    ]);
  });

  it("mostra o material como link e adiciona outro", async () => {
    const rfc = {
      id: "x1",
      titulo: "RFC 9110",
      tipo: "artigo" as const,
      endereco: "https://exemplo.org/rfc",
      removido: false,
    };
    const api = com(
      umCurso("c1", {
        modulos: [{ id: "m1", nome: "HTTP", removido: false, materiais: [rfc], conceito_ids: [] }],
      }),
    );
    const usuario = userEvent.setup();
    render(<Cursos api={api} />);

    expect(await screen.findByRole("link", { name: "RFC 9110" })).toHaveAttribute(
      "href",
      "https://exemplo.org/rfc",
    );
    await usuario.click(screen.getByRole("button", { name: "Adicionar material em HTTP" }));
    await usuario.type(screen.getByLabelText("Título"), "Aula");
    await usuario.selectOptions(screen.getByLabelText("Tipo"), "video");
    await usuario.click(screen.getByRole("button", { name: "Salvar" }));
    await usuario.click(screen.getByRole("button", { name: "Remover RFC 9110" }));

    expect(api.acoes).toEqual([
      "adicionarMaterial:c1:m1:Aula:video:null",
      "removerMaterial:c1:m1:x1",
    ]);
  });

  it("liga conceitos a um módulo e põe o curso em foco", async () => {
    const api = com(
      umCurso("c1", {
        nome: "Redes",
        modulos: [{ id: "m1", nome: "HTTP", removido: false, materiais: [], conceito_ids: [] }],
      }),
    );
    api.conceitos = [
      { id: "k1", nome: "Verbos", area: "Web", situacao: "aprovado", nivel: null },
      { id: "k2", nome: "Heap", area: "Dados", situacao: "aprovado", nivel: null },
    ];
    const usuario = userEvent.setup();
    render(<Cursos api={api} />);

    await usuario.click(await screen.findByRole("button", { name: "Ligar conceitos a HTTP" }));
    await usuario.type(screen.getByLabelText("Buscar conceito ou área"), "web");
    expect(screen.queryByRole("checkbox", { name: /Heap/ })).not.toBeInTheDocument();
    await usuario.click(screen.getByRole("checkbox", { name: /Verbos/ }));
    await usuario.click(screen.getByRole("button", { name: "Salvar" }));
    await usuario.click(screen.getByRole("button", { name: "Foco em Redes" }));

    expect(await screen.findByText(/sem conceito ligado/)).toBeInTheDocument();
    expect(api.acoes).toEqual(["ligarConceitos:c1:m1:k1", "mudarFocoDoCurso:c1:true"]);
  });

  it("só remove o curso depois de confirmar, e o removido pode voltar", async () => {
    const api = com(
      umCurso("c1", { nome: "Redes" }),
      umCurso("c2", { nome: "Web", removido: true }),
    );
    const usuario = userEvent.setup();
    render(<Cursos api={api} />);

    await usuario.click(await screen.findByRole("button", { name: "Remover Redes" }));
    expect(api.acoes).toEqual([]);
    await usuario.click(screen.getByRole("button", { name: "Remover" }));
    await usuario.click(screen.getByRole("button", { name: "Restaurar Web" }));

    expect(api.acoes).toEqual(["removerCurso:c1", "restaurarCurso:c2"]);
  });
});
