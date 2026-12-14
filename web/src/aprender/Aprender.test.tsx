import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ErroDaApi } from "../api/cliente";
import { ApiFalsa, umItemDaFila } from "../teste/apiFalsa";
import { Aprender } from "./Aprender";

function comFila(...itens: ReturnType<typeof umItemDaFila>[]) {
  const api = new ApiFalsa([]);
  api.fila = itens;
  return api;
}

const WEBHOOKS = umItemDaFila("i1", {
  nome: "Webhooks",
  area: "Integração",
  prioridade: "alta",
  origem: "projeto",
  origem_detalhe: "automações",
  contexto: "Receber eventos sem perguntar toda hora.",
});

describe("Aprender", () => {
  it("separa por andamento, na ordem que o servidor mandou, com a baixa à vista", async () => {
    const api = comFila(
      umItemDaFila("a", { nome: "Idempotência", andamento: "em_estudo" }),
      WEBHOOKS,
      umItemDaFila("b", { nome: "CORS", prioridade: "baixa" }),
      umItemDaFila("c", { nome: "Heap", andamento: "estudado" }),
    );
    render(<Aprender api={api} />);

    const pendentes = await screen.findByRole("region", { name: "Pendentes" });
    expect(
      within(pendentes)
        .getAllByRole("heading", { level: 3 })
        .map((t) => t.textContent),
    ).toEqual(["Webhooks", "CORS"]);
    expect(
      within(screen.getByRole("region", { name: "Em estudo" })).getByText("Idempotência"),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("region", { name: "Estudados" })).getByText("Heap"),
    ).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Adiados" })).not.toBeInTheDocument();
  });

  it("mostra por que aprender, de onde veio e se o Sabiá já conhece o assunto", async () => {
    const api = comFila({
      ...WEBHOOKS,
      conceito_id: "c1",
      aprofundamento: "Falta a assinatura do evento.",
    });
    render(<Aprender api={api} />);

    const item = await screen.findByRole("article", { name: "Webhooks" });
    expect(within(item).getByText("Receber eventos sem perguntar toda hora.")).toBeInTheDocument();
    expect(within(item).getByText(/Projeto: automações/)).toBeInTheDocument();
    expect(within(item).getByText(/Integração/)).toBeInTheDocument();
    expect(within(item).getByText("Falta a assinatura do evento.")).toBeInTheDocument();
    expect(within(item).getByText("Já está no Sabiá")).toBeInTheDocument();
  });

  it("muda a prioridade e o andamento, um de cada vez", async () => {
    const api = comFila(WEBHOOKS);
    const usuario = userEvent.setup();
    render(<Aprender api={api} />);
    const item = await screen.findByRole("article", { name: "Webhooks" });

    await usuario.selectOptions(within(item).getByLabelText("Prioridade"), "baixa");
    await usuario.selectOptions(await screen.findByLabelText("Andamento"), "em_estudo");

    expect(api.acoes).toEqual([
      'mudarItemDaFila:i1:{"prioridade":"baixa"}',
      'mudarItemDaFila:i1:{"andamento":"em_estudo"}',
    ]);
  });

  it("descarta só depois de confirmar, e dá para desfazer na hora", async () => {
    const api = comFila(WEBHOOKS);
    const usuario = userEvent.setup();
    render(<Aprender api={api} />);
    const item = await screen.findByRole("article", { name: "Webhooks" });

    await usuario.click(within(item).getByRole("button", { name: "Descartar" }));
    await usuario.click(within(item).getByRole("button", { name: "Cancelar" }));
    expect(api.acoes).toEqual([]);

    await usuario.click(within(item).getByRole("button", { name: "Descartar" }));
    await usuario.click(within(item).getByRole("button", { name: "Confirmar descarte" }));
    expect(await screen.findByRole("status")).toHaveTextContent("“Webhooks” foi descartado.");
    await waitFor(() => {
      expect(screen.queryByRole("article", { name: "Webhooks" })).not.toBeInTheDocument();
    });

    await usuario.click(screen.getByRole("button", { name: "Desfazer" }));
    expect(await screen.findByRole("article", { name: "Webhooks" })).toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
    expect(api.acoes).toEqual(["descartarItemDaFila:i1", "restaurarItemDaFila:i1"]);
  });

  it("guarda os descartados à parte, para restaurar depois", async () => {
    const api = comFila(umItemDaFila("d", { nome: "CORS", descartado_em: "2026-12-14T10:00:00Z" }));
    const usuario = userEvent.setup();
    render(<Aprender api={api} />);

    expect(await screen.findByText("A fila está vazia")).toBeInTheDocument();
    expect(screen.queryByRole("article", { name: "CORS" })).not.toBeInTheDocument();

    await usuario.click(screen.getByText("Descartados (1)"));
    await usuario.click(screen.getByRole("button", { name: "Restaurar CORS" }));

    expect(await screen.findByRole("article", { name: "CORS" })).toBeInTheDocument();
    expect(api.acoes).toEqual(["restaurarItemDaFila:d"]);
  });

  it("vazia, explica como a fila se enche e não cria card", async () => {
    render(<Aprender api={comFila()} />);

    expect(await screen.findByText("A fila está vazia")).toBeInTheDocument();
    expect(screen.getByText(/não cria card/)).toBeInTheDocument();
  });

  it("sem servidor, mostra o erro", async () => {
    const api = new ApiFalsa([]);
    api.fila = new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?");
    render(<Aprender api={api} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não consegui falar");
  });
});
