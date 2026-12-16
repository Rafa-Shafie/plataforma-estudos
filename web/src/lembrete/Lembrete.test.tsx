import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { AparelhoDoLembrete } from "../api/cliente";
import { ApiFalsa } from "../teste/apiFalsa";
import { FalhaNoAparelho, type Aparelho } from "./aparelho";
import { Lembrete } from "./Lembrete";

const INSCRICAO: AparelhoDoLembrete = {
  endereco: "https://web.push.apple.com/um-aparelho",
  chave_publica: "chave-do-aparelho",
  segredo: "segredo-do-aparelho",
};

class AparelhoFalso implements Aparelho {
  chaveUsada: string | null = null;
  recusa = false;

  constructor(
    private inscricao: AparelhoDoLembrete | null = null,
    private readonly comAvisos = true,
  ) {}

  suportado() {
    return this.comAvisos;
  }

  inscricaoAtual() {
    return Promise.resolve(this.inscricao);
  }

  inscrever(chavePublica: string) {
    if (this.recusa) return Promise.reject(new FalhaNoAparelho("Os avisos estão bloqueados."));
    this.chaveUsada = chavePublica;
    this.inscricao = INSCRICAO;
    return Promise.resolve(INSCRICAO);
  }

  cancelar() {
    this.inscricao = null;
    return Promise.resolve();
  }
}

describe("Lembrete", () => {
  it("liga neste aparelho com a chave do servidor", async () => {
    const usuario = userEvent.setup();
    const api = new ApiFalsa([]);
    const aparelho = new AparelhoFalso();
    render(<Lembrete api={api} aparelho={aparelho} />);

    await usuario.click(await screen.findByRole("button", { name: "Ligar neste aparelho" }));

    expect(await screen.findByText("Ligado neste aparelho.", { selector: ".dica" })).toBeVisible();
    expect(aparelho.chaveUsada).toBe("chave-do-servidor");
    expect(api.acoes).toContain(`ligarLembrete:${INSCRICAO.endereco}`);
  });

  it("ligado, muda a hora, testa e desliga", async () => {
    const usuario = userEvent.setup();
    const api = new ApiFalsa([]);
    const aparelho = new AparelhoFalso(INSCRICAO);
    render(<Lembrete api={api} aparelho={aparelho} />);
    const hora = await screen.findByRole("combobox", { name: "Avisar às" });
    expect(hora).toHaveValue("20");

    await usuario.selectOptions(hora, "7");
    expect(await screen.findByText("Vou avisar às 7h.")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Mandar aviso de teste" }));
    expect(await screen.findByText(/Aviso de teste enviado/)).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Desligar neste aparelho" }));

    expect(await screen.findByRole("button", { name: "Ligar neste aparelho" })).toBeVisible();
    expect(api.acoes).toContain("mudarHoraDoLembrete:7");
    expect(api.acoes).toContain(`testarLembrete:${INSCRICAO.endereco}`);
    expect(api.acoes).toContain(`desligarLembrete:${INSCRICAO.endereco}`);
  });

  it("explica quando o iPhone bloqueia os avisos", async () => {
    const usuario = userEvent.setup();
    const aparelho = new AparelhoFalso();
    aparelho.recusa = true;
    render(<Lembrete api={new ApiFalsa([])} aparelho={aparelho} />);

    await usuario.click(await screen.findByRole("button", { name: "Ligar neste aparelho" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Os avisos estão bloqueados.");
  });

  it("fora do app instalado, diz como abrir", async () => {
    render(<Lembrete api={new ApiFalsa([])} aparelho={new AparelhoFalso(null, false)} />);

    expect(await screen.findByText(/ícone da tela de início/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Ligar neste aparelho" })).not.toBeInTheDocument();
  });

  it("avisa quando o servidor não manda avisos", async () => {
    const api = new ApiFalsa([]);
    api.lembrete = { ...api.lembrete, chave_publica: null };
    render(<Lembrete api={api} aparelho={new AparelhoFalso()} />);

    expect(await screen.findByText(/ainda não está preparado/)).toBeInTheDocument();
  });
});
