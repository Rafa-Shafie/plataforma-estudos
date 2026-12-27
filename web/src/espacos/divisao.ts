// O espaço escolhido neste aparelho e o que há em cada um (ADR 0064). As contas e a divisão das
// áreas vêm prontas do servidor.
import { useCallback, useEffect, useState } from "react";

import type { ApiDeEspacos, EspacoComAreas } from "../api/cliente";

export interface Espaco extends EspacoComAreas {
  meta_de_novos: number;
  para_revisar: number;
}

const CHAVE = "sabia.espaco";

export function espacoGuardado(): string | null {
  try {
    return localStorage.getItem(CHAVE);
  } catch {
    return null;
  }
}

export function guardarEspaco(espacoId: string): void {
  try {
    localStorage.setItem(CHAVE, espacoId);
  } catch {
    // Sem armazenamento (aba privada): vale só enquanto a tela está aberta.
  }
}

/** O guardado, se ainda existe; senão, o padrão. */
export function escolherEspaco<E extends EspacoComAreas>(
  espacos: readonly E[],
  escolhido: string | null,
): E | undefined {
  return espacos.find((e) => e.id === escolhido) ?? espacos.find((e) => e.padrao);
}

/** Se a área é daquele espaço. A que não está em nenhum, e a falta de área, são do padrão. */
export function areaEDoEspaco(
  espacos: readonly EspacoComAreas[],
  espaco: EspacoComAreas,
  area: string | null,
): boolean {
  const dono = espacos.find((e) => e.areas.some((a) => a.area === area));
  return dono === undefined ? espaco.padrao : dono.id === espaco.id;
}

interface Carga {
  /** Nulo até a primeira resposta. Vazio se a busca falhou: o app segue sem separar. */
  espacos: Espaco[] | null;
  recarregar: () => void;
}

/** `momento` muda quando vale buscar de novo (ex.: ao trocar de aba). */
export function useEspacos(api: ApiDeEspacos, momento: string): Carga {
  const [espacos, setEspacos] = useState<Espaco[] | null>(null);
  const [versao, setVersao] = useState(0);
  useEffect(() => {
    let ignorar = false;
    Promise.all([api.buscarEspacos(), api.buscarRevisaoDosEspacos()]).then(
      ([lista, revisoes]) => {
        if (ignorar) return;
        setEspacos(
          lista.map((espaco) => {
            const revisao = revisoes.find((r) => r.espaco_id === espaco.id);
            return {
              ...espaco,
              meta_de_novos: revisao?.meta_de_novos ?? 0,
              para_revisar: revisao?.para_revisar ?? 0,
            };
          }),
        );
      },
      () => {
        if (!ignorar) setEspacos((antes) => antes ?? []);
      },
    );
    return () => {
      ignorar = true;
    };
  }, [api, momento, versao]);
  const recarregar = useCallback(() => {
    setVersao((anterior) => anterior + 1);
  }, []);
  return { espacos, recarregar };
}
