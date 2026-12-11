# 0042 — Aprovação automática de cards, por política que o Rafael liga

- **Status:** Aceita (2026-12-11) · **Data:** 2026-12-10 · **Origem:** pedido do Rafael em 2026-12-10; muda, só com a política ligada, a ADR 0019 e a ADR 0027; antecipa a ADR 0031

## Contexto
Tudo o que a IA cria nasce proposto e espera o Rafael aprovar (ADR 0019). Na prática a fila só cresce: em 2026-12-10 havia 266 cards propostos e 15 ativos. O despejo funciona; o que não funciona é aprovar um por um.

Um limite que nenhuma regra resolve: **a plataforma não sabe se um verso está certo.** Ela confere forma, repetição e procedência. Quem escreve o verso é o assistente.

## Decisão
1. **Primeiro o desfazer.** Suspender e corrigir o que já foi aprovado (ADR 0031) sai da F2 e vem antes da aprovação automática. A revisão ganha o botão "está errado", que suspende o card na hora. Nada é apagado e o histórico fica.
2. **Um interruptor na PWA, desligado de fábrica.** Nenhuma ferramenta MCP liga, desliga ou aprova. Desligado, tudo funciona como hoje.
3. **Ligado, entram direto na revisão** os cards de `registrar_despejo` e de `propor_cards`. O conceito novo entra junto quando pelo menos um card dele entra.
4. **Fica na fila, com o motivo à vista,** o card que: o assistente marcou como duvidoso (a marca só serve para segurar, nunca para liberar); tem frente muito parecida com outra do mesmo conceito; é de um conceito novo com nome muito parecido com o de um que já existe; ou tem verso igual à frente. "Muito parecida" é uma conta de palavras em comum, sem LLM: repetição de sentido com outras palavras não é detectada.
5. **Rastro.** Cada aprovação guarda quando, por quem (Rafael ou política), a versão da política e o motivo. A PWA mostra o que entrou sozinho e o que ficou.
6. **A fila antiga não entra sozinha.** Há um botão "aprovar tudo o que espera", com a contagem e confirmação; é um ato do Rafael, não da política.
7. **Duas chamadas ao mesmo tempo não duplicam:** a conferência de repetição passa a travar o conceito no banco.

## Como ficou (2026-12-11)
- "Muito parecida" é a fração de palavras em comum, sem acento, plural em "s" nem artigos e preposições: a partir de 0,8 para frentes e 0,75 para nomes de conceito. "Não", "sem", "como" e "quando" contam.
- A comparação de frentes inclui os cards em qualquer situação (e o que diziam antes de corrigidos).
- O rastro fica no próprio card: `rafael`, `lote` (o "aprovar tudo") ou `politica`, com o instante e a versão.
- O "aprovar tudo" aprova só o que estava na tela, e o último lote pode ser devolvido à fila enquanto os cards não forem respondidos.
- A trava é no banco, para todas as propostas (uma para conceitos, outra para cards): o app tem um usuário só.
- Com a política desligada, a marca de dúvida não é guardada: nada muda em relação a antes.

## Consequências
- O limite de 10 cards novos por dia (ADR 0018) não muda: a revisão diária não cresce por causa disto, a fila de novos cresce. A aprovação deixa de ser um filtro de volume.
- Um card errado pode ser estudado até ser notado. A proteção é o botão "está errado", na hora em que o verso aparece.
- Texto injetado num assistente (um e-mail ou material malicioso) pode virar card ativo, e não só proposta. O estrago é um card estranho na revisão, que se suspende.
- A descrição das ferramentas do MCP passa a dizer que a proposta pode entrar direto.
- A confiança antes de revelar (ADR 0037 e ADR 0041, item 7) passa para depois disto.

## Alternativas descartadas
Nota de confiança dada pelo próprio modelo (não prova nada); um segundo modelo conferindo no servidor (custo recorrente e LLM no núcleo, contra a ADR 0008); aprovar tudo sem fila de exceção; uma ferramenta MCP de aprovar.
