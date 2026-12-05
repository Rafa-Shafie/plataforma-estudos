# Registros de decisão de arquitetura (ADRs)

Cada ADR registra **uma** decisão que afeta o código: contexto, decisão, consequências. Origem: seção 0 do [briefing](../briefing.md).

- **Status:** `Proposta` (escrita pelo agente) → `Aceita` (o Rafael aprovou) → `Substituída por NNNN`. ADR aceita não é editada: cria-se outra que a substitui.
- **Numeração:** sequencial deste repositório. O briefing cita a "ADR 0007" do Segundo Cérebro; aqui ela é chamada de **SC-ADR 0007**.
- **Formato:** curto (Nygard): Contexto, Decisão, Consequências, Alternativas descartadas quando houver.

| Nº | Decisão | Status |
|---|---|---|
| [0001](0001-usuario-unico.md) | Ferramenta pessoal de usuário único | Aceita |
| [0002](0002-python-ponta-a-ponta.md) | Python ponta a ponta no back-end | Aceita |
| [0003](0003-monolito-modular-hexagonal.md) | Monólito modular, 4 contextos, núcleo hexagonal | Aceita |
| [0004](0004-arquitetura-garantida-por-ferramenta.md) | Arquitetura garantida por ferramenta no CI | Aceita |
| [0005](0005-integracao-entre-contextos.md) | Contextos só se integram por `contratos` e eventos | Aceita |
| [0006](0006-postgres-verdade-neo4j-projecao.md) | Postgres como verdade, Neo4j como projeção via outbox | Aceita |
| [0007](0007-algoritmos-atras-de-portas.md) | Algoritmos atrás de portas | Aceita |
| [0008](0008-llm-nunca-calcula.md) | LLM nunca calcula métrica, plano nem nota | Aceita |
| [0009](0009-metricas-de-recuperacao.md) | Métrica de recuperação; tempo estudado não é métrica | Aceita |
| [0010](0010-rest-e-mcp-mesmos-casos-de-uso.md) | REST e MCP são portas para os mesmos casos de uso | Aceita |
| [0011](0011-conceito-fino-e-area.md) | Conceito fino agrupado em área; nó fino nunca é apagado | Aceita |
| [0012](0012-estados-do-conceito-e-zoom.md) | Estados do conceito e zoom automático | Aceita |
| [0013](0013-divida-de-revisao.md) | Dívida de revisão: aquecimento, trava leve, orçamento, metas | Aceita |
| [0014](0014-politica-de-avaliacao.md) | Política de avaliação como estratégia por instituição | Aceita |
| [0015](0015-previsao-de-nota-em-faixa.md) | Previsão de nota em faixa, validada contra a nota real | Aceita |
| [0016](0016-hospedagem-opcao-a.md) | Hospedagem opção A com plano de saída | Aceita |
| [0017](0017-pwa-em-react-vite.md) | PWA em React + Vite | Aceita |
| [0018](0018-notas-de-revisao-e-limite-de-novos.md) | Notas de revisão (4) e limite de 10 cards novos por dia | Aceita |
| [0019](0019-origem-e-aprovacao-de-cards-e-conceitos.md) | Origem e aprovação de cards e conceitos propostos | Aceita |
| [0020](0020-vencimento-por-dia-como-no-anki.md) | Vencimento por dia, como no Anki | Aceita |
| [0021](0021-agendador-fsrs.md) | Agendador FSRS: configuração e dados guardados | Aceita |
| [0022](0022-persistencia-no-postgres.md) | Persistência no Postgres | Aceita |
| [0023](0023-api-rest.md) | API REST (FastAPI) | Aceita |
| [0024](0024-pwa-revisao-e-aprovacao.md) | PWA da F1: revisão e aprovação | Aceita |
| [0025](0025-conceito-e-cards-de-uma-vez.md) | Decidir sobre o conceito e os cards dele de uma vez | Proposta |
| [0026](0026-endereco-publico.md) | Endereço público: subdomínios do rafashafie.site | Proposta |
