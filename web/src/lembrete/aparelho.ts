// O que o lembrete precisa do navegador (ADR 0055), separado para os testes usarem um falso.
import type { AparelhoDoLembrete } from "../api/cliente";

export interface Aparelho {
  /** No iPhone só há avisos com o app aberto pelo ícone da tela de início. */
  suportado(): boolean;
  inscricaoAtual(): Promise<AparelhoDoLembrete | null>;
  /** Precisa ser chamado direto de um toque: é quando o iPhone pergunta se pode avisar. */
  inscrever(chavePublica: string): Promise<AparelhoDoLembrete>;
  cancelar(): Promise<void>;
}

/** Uma falha do aparelho, com o texto que vai para a tela. */
export class FalhaNoAparelho extends Error {}

export const aparelhoDoNavegador: Aparelho = {
  suportado: () =>
    "serviceWorker" in navigator && "PushManager" in window && "Notification" in window,

  async inscricaoAtual() {
    const registro = await navigator.serviceWorker.getRegistration();
    const inscricao = await registro?.pushManager.getSubscription();
    return inscricao ? ler(inscricao) : null;
  },

  async inscrever(chavePublica) {
    const permissao = await Notification.requestPermission();
    if (permissao !== "granted") {
      throw new FalhaNoAparelho(
        "Os avisos estão bloqueados. No iPhone: Ajustes → Notificações → Estudos.",
      );
    }
    const registro = await navigator.serviceWorker.getRegistration();
    if (registro === undefined) {
      throw new FalhaNoAparelho("O app ainda está se instalando. Feche, abra e tente de novo.");
    }
    // Uma inscrição antiga pode ser de outra chave: começa do zero.
    await (await registro.pushManager.getSubscription())?.unsubscribe();
    const nova = await registro.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: paraBytes(chavePublica),
    });
    return ler(nova);
  },

  async cancelar() {
    const registro = await navigator.serviceWorker.getRegistration();
    await (await registro?.pushManager.getSubscription())?.unsubscribe();
  },
};

function ler(inscricao: PushSubscription): AparelhoDoLembrete {
  const chaves = inscricao.toJSON().keys;
  return {
    endereco: inscricao.endpoint,
    chave_publica: chaves?.p256dh ?? "",
    segredo: chaves?.auth ?? "",
  };
}

function paraBytes(base64: string): Uint8Array<ArrayBuffer> {
  const texto = atob(base64.replaceAll("-", "+").replaceAll("_", "/"));
  const bytes = new Uint8Array(texto.length);
  for (let i = 0; i < texto.length; i += 1) bytes[i] = texto.charCodeAt(i);
  return bytes;
}
