# 0003 — Monólito modular, 4 contextos, núcleo hexagonal

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (arquitetura) e seções 5.2 e 5.3

## Contexto
Um usuário, um deploy. As regras de negócio moram em Conhecimento e Prática; Avaliação é leitura; Ingestão é pipeline com aprovação humana.

## Decisão
- Monólito modular em `src/estudos/` com 4 contextos: `conhecimento`, `pratica`, `avaliacao`, `ingestao`.
- Cada contexto em quatro pacotes: `dominio/`, `aplicacao/` (casos de uso e `portas.py`), `adaptadores/{entrada,saida}/` e `contratos/`.
- `compartilhado/` (núcleo mínimo, só stdlib) e `plataforma/` (raiz de composição que liga tudo).
- DDD tático (agregados e eventos) só em Conhecimento e Prática. Avaliação usa consultas diretas sobre modelos de leitura próprios (CQRS leve).
- Portas de saída: repositórios, `ProjecaoDoGrafo`, `Agendador`, `EstimadorDeDominio`, `PrevisorDeNota`, `ProvedorDeEmbeddings`, `Relogio`, `Notificador`.

## Consequências
- Fronteiras claras permitem separar um contexto no futuro, se fizer sentido.
- Nome do pacote `estudos` é provisório até o projeto ter nome.
- Contexto novo exige ADR e atualização de `.importlinter` e dos testes de arquitetura.

## Alternativas descartadas
Microsserviços: custo sem benefício para um usuário.
