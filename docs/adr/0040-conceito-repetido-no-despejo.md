# 0040 — Conceito repetido num despejo é reaproveitado

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** pergunta em aberto da fatia 6b (PR A) e decisão do Rafael; completa a ADR 0029

## Contexto
O despejo propõe conceitos novos. Se o assistente mandar "Heap" quando "Heap" já existe, nasce uma segunda cópia, e os cards e o histórico de revisão se dividem entre as duas. A ADR 0027 já evita card repetido, mas não conceito repetido.

## Decisão
- Se um conceito novo do despejo tem o **mesmo nome e a mesma área** de um que já existe (proposto ou aprovado), os cards vão para o existente, e a resposta avisa qual foi reaproveitado.
- "Mesmo" ignora acento, maiúscula e espaço sobrando, como a busca (ADR 0027). Sem área só combina com sem área: o "Heap" de memória e o de estruturas de dados continuam separados.
- O conceito existente **não muda**: nome, área e nível ficam como estão.
- Conceito descartado não é reaproveitado.
- Vale para o despejo. O formulário "Novo conceito" da PWA continua criando o que o Rafael escrever.

## Consequências
- Cards novos num conceito aprovado nascem propostos, como sempre (ADR 0019).
- Se o assistente omitir a área ou escrevê-la de outro jeito, ainda nasce um segundo conceito: o Rafael vê na aprovação e descarta. A ferramenta orienta o assistente a consultar antes de propor.
- Juntar conceitos que já ficaram repetidos fica para a deduplicação.
