import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Entrada } from "./Entrada";

const abrir = () =>
  render(
    <Entrada>
      <p>o app</p>
    </Entrada>,
  );

describe("tela de início (ADR 0063)", () => {
  afterEach(() => {
    sessionStorage.clear();
    vi.unstubAllEnvs();
  });

  it("na demonstração, convida a entrar sem login (ADR 0067)", async () => {
    vi.stubEnv("VITE_DEMONSTRACAO", "sim");
    const usuario = userEvent.setup();
    abrir();

    expect(screen.getByText(/dados inventados/)).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Entrar sem login" }));

    expect(screen.getByText("o app")).toBeInTheDocument();
  });

  it("aparece antes do app, com um botão de entrar", () => {
    abrir();

    expect(screen.getByRole("heading", { name: "Sabiá" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Entrar" })).toBeInTheDocument();
    expect(screen.queryByText("o app")).not.toBeInTheDocument();
  });

  it("o botão leva ao app", async () => {
    const usuario = userEvent.setup();
    abrir();

    await usuario.click(screen.getByRole("button", { name: "Entrar" }));

    expect(screen.getByText("o app")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Entrar" })).not.toBeInTheDocument();
  });

  it("não volta enquanto o app segue aberto, nem se a página recarrega", async () => {
    const usuario = userEvent.setup();
    const primeira = abrir();
    await usuario.click(screen.getByRole("button", { name: "Entrar" }));
    primeira.unmount();

    abrir();

    expect(screen.getByText("o app")).toBeInTheDocument();
  });
});
