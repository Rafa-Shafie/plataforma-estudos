# 0029 — Despejo: o primeiro caso de uso da Ingestão

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 1 (ponto 2); ADR 0005 e ADR 0025

## Contexto
O despejo é o que o Rafael lembra de uma aula, escrito de memória. O assistente compara, aponta lacunas e propõe. É preciso saber depois de onde veio cada proposta, sem pôr regra na ferramenta MCP.

## Decisão
- `RegistrarDespejo`, na Ingestão, guarda o texto e cria **numa transação só** todas as propostas: conceitos novos com cards e cards para conceitos existentes, com origem `despejo`. Ou entra tudo, ou nada.
- A Ingestão usa `ConsultaDeConceitos` e `ComandosDeConceitos` (Conhecimento) e um contrato novo, **`ComandosDeCards`**, publicado por Prática. O adendo cita só os comandos de conceito, que não criam cards.
- A ligação despejo → propostas fica numa tabela da Ingestão (esquema `ingestao`). `Card` e `Conceito` não ganham campo por causa disso.
- O mesmo texto no mesmo dia de estudo não registra de novo: devolve o que já foi criado.
- A análise de lacunas é do assistente, na conversa; a plataforma não a calcula nem a guarda como métrica (ADR 0008).
- **Despejo depois de prova** guarda assunto e dúvida, nunca o enunciado.

## Consequências
- Primeiro código e primeiras tabelas da Ingestão; o repositório entra no teste de contrato.
- O termo "Despejo" passa de Prática para Ingestão.
- Mostrar na tela de aprovação de qual despejo veio a proposta fica para depois (exige uma consulta publicada pela Ingestão).

## Alternativas descartadas
Um campo `despejo_id` em card e conceito: espalharia a procedência por dois contextos.
