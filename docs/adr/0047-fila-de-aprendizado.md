# 0047 — Fila de aprendizado: o que falta estudar, separado do que se revisa

- **Status:** Aceita (2026-12-11) · **Data:** 2026-12-11 · **Origem:** pedido do Rafael em 2026-12-11

## Contexto
Os assistentes identificam conceitos em projetos, cursos e conversas e propõem cards direto. Isso enche a revisão de assunto que o Rafael ainda não estudou. Falta um lugar para "preciso aprender isto" que não seja a revisão espaçada.

## Decisão
1. **A fila mora em Conhecimento**, sem contexto novo. É um agregado próprio (`ItemDaFila`), com tabela própria (`conhecimento.item_da_fila`). Não é um `Conceito` com mais um estado: situação, andamento e agenda de revisão não se misturam.
2. **Nada vira card sozinho.** Registrar ou marcar como estudado não cria conceito nem card. O fluxo de propor, aprovar e revisar continua igual.
3. **O assistente registra e consulta; só o Rafael muda.** No MCP há duas ferramentas: `registrar_na_fila_de_aprendizado` e `consultar_fila_de_aprendizado`. Prioridade e andamento de um item existente só mudam na PWA. O assistente sugere a prioridade ao criar. A única mudança de andamento que ele provoca é pelo aprofundar, que reabre o estudado ou adiado.
4. **Repetição, sem LLM no servidor.** Mesmo nome (sem acento, maiúscula, artigo, preposição ou plural em "s") e mesma área: é o mesmo item, e nada muda. Nome parecido (metade ou mais das palavras em comum), ou mesmo nome em outra área: o item não é criado; o assistente recebe o parecido e só cria se disser que é outro assunto. Sinônimo com palavras diferentes o servidor não reconhece: quem julga é o assistente, que consulta a fila antes.
5. **Conceito que já existe não é recriado.** O item mostra o conceito de mesmo nome, achado na hora da consulta, sem vínculo gravado: um conceito criado depois também aparece.
6. **Ordem:** em estudo, depois pendentes, adiados e estudados; dentro de cada grupo, por prioridade e depois pelo mais antigo.
7. **Sem dado pessoal.** O servidor recusa e-mail e número longo (CPF, telefone, cartão) em qualquer texto do item. Isso pega só o óbvio: nome de cliente ou dado interno do trabalho depende da instrução dada ao assistente.

## Consequências
- Entra uma migração (tabela nova; nada existente muda).
- A comparação de textos da aprovação automática passa para `compartilhado/texto.py`, para os dois contextos usarem a mesma, sem mudar o comportamento dela.
- Quando o grafo e o Currículo (ADR 0039) chegarem, a fila é candidata a entrada deles.
- Ficaram de fora do primeiro corte: criar ou apagar item pela PWA (item indesejado se adia) e avisar quando um item estudado ainda não tem card.

## Alternativas descartadas
- Um estado a mais no `Conceito`: mistura aprendizado com revisão e enche a busca de conceitos que não se sabe.
- Um quinto contexto: complexidade sem ganho para uma lista.
- Card suspenso ou arquivado como "para depois": o card já pressupõe que o assunto foi estudado.
- Deduplicar por embeddings ou por chamada a um LLM no servidor: custo, chave guardada e resposta não determinística.
