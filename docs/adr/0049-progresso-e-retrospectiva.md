# 0049 — Aba Progresso e retrospectiva do ano

- **Status:** Proposta · **Data:** 2026-12-12 · **Origem:** pedido do Rafael em 2026-12-12; antecipa parte do que o briefing prevê para a F3 e a F5

## Contexto
O Rafael quer ver quanto estuda, onde vai bem ou mal e quando a confiança enganou. Não há tela planejada para isso. O dado já existe: cada resposta grava o evento `RevisaoRegistrada` no outbox.

## Decisão
1. A conta mora em **Avaliação** e é feita por código (ADR 0008). A PWA só mostra.
2. Avaliação mantém um modelo de leitura próprio, alimentado pelos eventos (`v1` e `v2`) do outbox, com cursor próprio. Não usa `publicado_em`, que é do consumidor da F3, nem lê tabela de outro contexto. Nome e área do conceito vêm de uma consulta publicada por Conhecimento; o texto do card, de uma publicada por Prática. O que falta é processado quando a tela é aberta.
3. A tela mostra: respostas e cards diferentes por dia, semana (segunda a domingo), mês e ano, e os novos contra a meta; as notas dadas; o aproveitamento por área e por conceito; o acerto em cada grau de confiança; a lista **"achava que sabia"** (Seguro ou Certeza, e errou) e a **"achava que não"** (Chutando, e acertou).
4. Regras:
   - acerto é difícil, bom ou fácil;
   - aproveitamento e confiança contam só a primeira resposta de cada card no dia de estudo (as repetições depois de um erro entram só no volume);
   - **bem** a partir de 85%, **mais ou menos** de 60% a 84%, **mal** abaixo de 60%;
   - com menos de 5 respostas, "dados insuficientes".
5. Tempo estudado não entra (ADR 0009).
6. **Retrospectiva:** aparece de 15 de dezembro a 15 de janeiro, sobre o ano que termina.

## Consequências
- Primeira migração de Avaliação (tabelas do modelo de leitura).
- Antes de implementar, conferir que há um evento para cada revisão gravada.
- O "desfazer" da ADR 0032 vai precisar publicar um evento.
- Ficam para depois: tipos de erro (F2), domínio e retenção por conceito (F3).

## Alternativas descartadas
- Calcular dentro de Prática: mistura o relatório com o contexto que grava a revisão.
- Avaliação ler `pratica.revisao`: quebra a fronteira entre contextos.
- Calcular na PWA: regra fora do servidor, que o MCP não alcançaria.
