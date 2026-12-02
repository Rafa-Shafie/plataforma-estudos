# 0005 — Contextos só se integram por `contratos` e eventos

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 5.2 ("eventos de domínio ligam os contextos em processo")

## Contexto
O briefing diz que Avaliação faz "consultas diretas". Ler as tabelas de Prática e de Conhecimento direto acopla os contextos pelo banco e o import-linter não vê isso.

## Decisão
- Cada contexto publica o que os outros podem usar em `contratos/`: eventos de integração, DTOs e interfaces (`Protocol`) de consulta ou comando. Só stdlib e `compartilhado`.
- Outro contexto importa **apenas** `contratos`. Quem implementa uma interface de `contratos` é a `aplicacao` do dono; a ligação acontece em `plataforma`.
- Eventos viajam em processo. **Avaliação mantém modelos de leitura próprios**, alimentados pelos eventos de Prática e de Conhecimento, em vez de ler as tabelas deles.
- Domínio e aplicação de um contexto não sabem que existe barramento: publicam eventos por uma porta.

## Consequências
- Desvia de leve da redação do briefing (consulta direta), com o mesmo efeito para o usuário e fronteira verificável. Desvio aprovado pelo Rafael em 2026-12-02.
- Reconstruir um modelo de leitura exige reprocessar eventos (ou refazer a partir da fonte): previsto como tarefa de manutenção.
