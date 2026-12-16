// O arquivo que o service worker carrega, rodado contra um `self` de mentira.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { runInNewContext } from "node:vm";

import { describe, expect, it } from "vitest";

const CODIGO = readFileSync(resolve(process.cwd(), "public/lembrete-sw.js"), "utf-8");

interface Evento {
  data?: { json: () => unknown };
  notification?: { close: () => void };
  waitUntil: (promessa: Promise<unknown>) => void;
}

function carregar(janelas: { focus: () => Promise<void> }[] = []) {
  const ouvintes = new Map<string, (evento: Evento) => void>();
  const mostrados: [string, { body: string }][] = [];
  const abertas: string[] = [];
  runInNewContext(CODIGO, {
    self: {
      addEventListener: (nome: string, ouvinte: (evento: Evento) => void) => {
        ouvintes.set(nome, ouvinte);
      },
      registration: {
        showNotification: (titulo: string, opcoes: { body: string }) => {
          mostrados.push([titulo, opcoes]);
          return Promise.resolve();
        },
      },
      clients: {
        matchAll: () => Promise.resolve(janelas),
        openWindow: (endereco: string) => {
          abertas.push(endereco);
          return Promise.resolve();
        },
      },
    },
  });
  async function disparar(nome: string, evento: Partial<Evento> = {}) {
    const esperas: Promise<unknown>[] = [];
    ouvintes.get(nome)?.({ ...evento, waitUntil: (p) => esperas.push(p) });
    await Promise.all(esperas);
  }
  return { disparar, mostrados, abertas };
}

describe("lembrete-sw.js", () => {
  it("mostra o que o servidor mandou", async () => {
    const sw = carregar();

    await sw.disparar("push", {
      data: { json: () => ({ titulo: "Sabiá", corpo: "8 cards para revisar" }) },
    });

    expect(sw.mostrados).toHaveLength(1);
    expect(sw.mostrados[0]?.[0]).toBe("Sabiá");
    expect(sw.mostrados[0]?.[1].body).toBe("8 cards para revisar");
  });

  it("mostra algo mesmo sem texto, como o iPhone exige", async () => {
    const sw = carregar();

    await sw.disparar("push");

    expect(sw.mostrados[0]?.[1].body).toBe("Há cards para revisar.");
  });

  it("o toque no aviso abre o app, ou volta para ele", async () => {
    let focos = 0;
    const fechado = carregar();
    const aberto = carregar([
      {
        focus: () => {
          focos += 1;
          return Promise.resolve();
        },
      },
    ]);
    const toque = { notification: { close: () => undefined } };

    await fechado.disparar("notificationclick", toque);
    await aberto.disparar("notificationclick", toque);

    expect(fechado.abertas).toEqual(["/"]);
    expect([aberto.abertas, focos]).toEqual([[], 1]);
  });
});
