import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ApiFalsa, umEspaco } from "../teste/apiFalsa";
import { Espacos } from "./Espacos";
import type { Espaco } from "./divisao";

const TEC: Espaco = {
  ...umEspaco("tec", {
    nome: "Tecnologia",
    padrao: true,
    areas: [{ area: "Redes", conceitos: 2 }],
  }),
  meta_de_novos: 10,
  para_revisar: 3,
};
const INGLES: Espaco = {
  ...umEspaco("ing", { nome: "Inglês" }),
  meta_de_novos: 5,
  para_revisar: 0,
};

function abrir(espacos = [TEC, INGLES]) {
  const api = new ApiFalsa([]);
  const aoMudar = vi.fn();
  render(<Espacos api={api} espacos={espacos} aoMudar={aoMudar} />);
  return { api, aoMudar, usuario: userEvent.setup() };
}

const espaco = (nome: string) => within(screen.getByRole("region", { name: nome }));

describe("Espacos", () => {
  it("mostra a soma das metas de todos os espaços", () => {
    abrir();
    expect(screen.getByText("15 cards novos por dia")).toBeInTheDocument();
  });

  it("cria um espaço, limpa o campo e pede a lista de novo", async () => {
    const { api, aoMudar, usuario } = abrir();

    await usuario.type(screen.getByLabelText("Nome"), " Espanhol ");
    await usuario.click(screen.getByRole("button", { name: "Criar espaço" }));

    expect(api.acoes).toEqual(["criarEspaco:Espanhol"]);
    expect(aoMudar).toHaveBeenCalledOnce();
    expect(screen.getByLabelText("Nome")).toHaveValue("");
    expect(screen.getByRole("status")).toHaveTextContent("Espaço criado");
  });

  it("se o servidor recusa, mostra o motivo e guarda o que foi digitado", async () => {
    const { api, aoMudar, usuario } = abrir();
    api.falhaNaProximaAcao = "Já existe um espaço com esse nome.";

    await usuario.type(screen.getByLabelText("Nome"), "Inglês");
    await usuario.click(screen.getByRole("button", { name: "Criar espaço" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Já existe um espaço com esse nome.");
    expect(screen.getByLabelText("Nome")).toHaveValue("Inglês");
    expect(aoMudar).not.toHaveBeenCalled();
  });

  it("muda a meta, inclusive para zero", async () => {
    const { api, usuario } = abrir();
    const campo = espaco("Inglês").getByLabelText("Cards novos por dia");
    expect(screen.queryByRole("button", { name: "Salvar meta" })).not.toBeInTheDocument();

    await usuario.clear(campo);
    await usuario.type(campo, "0");
    expect(espaco("Inglês").getByText(/só voltam os cards/)).toBeInTheDocument();
    await usuario.click(espaco("Inglês").getByRole("button", { name: "Salvar meta" }));

    expect(api.acoes).toEqual(["mudarMetaDoEspaco:ing:0"]);
  });

  it("move uma área, renomeia e muda a ordem", async () => {
    const { api, usuario } = abrir();

    await usuario.click(espaco("Tecnologia").getByText("1 área"));
    await usuario.selectOptions(
      espaco("Tecnologia").getByLabelText("Mover Redes para outro espaço"),
      "Inglês",
    );
    await usuario.click(screen.getByRole("button", { name: "Renomear Inglês" }));
    const nome = screen.getByLabelText("Nome do espaço");
    await usuario.clear(nome);
    await usuario.type(nome, "Línguas");
    await usuario.click(screen.getByRole("button", { name: "Salvar nome" }));
    await usuario.click(screen.getByRole("button", { name: "Subir Inglês" }));

    expect(api.acoes).toEqual([
      "moverArea:Redes:ing",
      "renomearEspaco:ing:Línguas",
      "ordenarEspacos:ing,tec",
    ]);
  });

  it("só oferece tirar o espaço vazio que não é o padrão", async () => {
    const { api, usuario } = abrir([{ ...TEC, areas: [] }, INGLES]);

    expect(screen.queryByRole("button", { name: "Tirar Tecnologia" })).not.toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Tirar Inglês" }));

    expect(api.acoes).toEqual(["tirarEspaco:ing"]);
  });
});
