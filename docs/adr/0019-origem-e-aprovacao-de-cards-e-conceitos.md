# 0019 — Origem e aprovação de cards e conceitos

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seções 5.2 e 9 (card ou correção errada gerada por IA); decisão do Rafael

## Contexto
Na F1 os cards nascem pelo ChatGPT ou pelo Claude (MCP: `criar_cards`, `registrar_despejo`). O briefing diz que o Rafael aprova o que a IA propõe, e a ADR 0011 proíbe a IA de criar conceito direto. Mais tarde nascem cards de erros (F2) e de importação (F5).

## Decisão
- **Conceitos e cards criados por IA nascem *propostos*** e só entram na revisão depois de aprovados pelo Rafael, numa tela de aprovação da PWA (aprovar, editar ou descartar). Na fatia 1 existem aprovar e descartar; editar vem com a tela.
- **Um card só é aprovado se o conceito dele estiver aprovado.** O conceito é aprovado primeiro, na mesma tela.
- **Só uma proposta pode ser descartada.** Conceito ou card aprovado nunca é descartado nem apagado (ADR 0011); mudanças depois disso são outra decisão.
- Cada card guarda a **origem** (hoje `manual` e `despejo`). Uma origem nova entra junto com a fase que a cria, sem mexer no modelo.
- **Tipos de card:** o card tem `tipo` e conteúdo próprio de cada tipo. Hoje só existe `pergunta_resposta` (frente e verso). Lacuna e múltipla escolha entram quando forem usadas; o ponto de extensão já existe, os tipos vazios não.
- **Dia de estudo:** o dia vira às **03:00**, no fuso `America/Sao_Paulo`, como configuração (ADR 0018). O dia de estudo de cada revisão fica gravado nela, para o histórico não mudar se a configuração mudar.
- **O limite diário de novos conta primeiras respostas.** Um card é "novo" até a primeira vez que é respondido; rever um card já conhecido não consome o limite, e cards vencidos nunca são cortados.
- Os eventos de Prática (`RevisaoRegistrada`) moram em `contratos`, e o domínio os usa direto. É a forma mais simples enquanto o evento de domínio e o de integração forem iguais; se um dia divergirem, separa-se.

## Consequências
- A PWA precisa de uma tela de aprovação (fatia 5), e o MCP só **propõe** (fatia 6).
- Prática consulta Conhecimento pela interface `ConsultaDeConceitos` (em `contratos`); a ligação acontece em `plataforma` (ADR 0005).
- **Em aberto, para a fatia 2 (FSRS):** quando um card "vence". Hoje vence no instante exato que a agenda manda (`vence_em <= agora`). Com intervalos de dias, o Anki trata o vencimento como o dia, não a hora; se o Rafael preferir isso, a mudança fica numa função só (`Card.esta_vencido`).
