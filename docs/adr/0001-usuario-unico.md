# 0001 — Ferramenta pessoal de usuário único

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (tipo de projeto, papel do Rafael)

## Contexto
A plataforma é de uso real e contínuo pelo Rafael, como a Cifra e o agregador de saúde. Entra no roadmap antes da Liga Familiar.

## Decisão
Um único usuário. Sem cadastro, perfis, multi-tenancy nem escala horizontal. O acesso é protegido por Cloudflare Access (PWA) e autenticação no MCP.

## Consequências
- Cabe um monólito e bancos em planos grátis; nenhum identificador de usuário nas tabelas.
- Elo no lugar de TRI e personalização do FSRS só no histórico dele (ADR 0007).
- Virar multiusuário depois seria mudança grande (identificador de usuário em tudo): só se um dia valer a pena, com ADR nova.
- O Claude Code constrói; o Rafael orienta, aprova planos e ADRs e usa. As decisões de domínio são dele.
