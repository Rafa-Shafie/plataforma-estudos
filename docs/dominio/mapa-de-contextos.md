# Mapa de contextos

Fonte: briefing seção 5.2 e ADRs 0003 e 0005. Na F0 existem só as pastas e as regras; nenhuma classe de negócio.

## Os quatro contextos

| Contexto | Responsabilidade | Modelo | Publica (contratos) | Consome |
|---|---|---|---|---|
| **Conhecimento** | Conceitos, áreas, relações, estados | DDD tático: agregado `Conceito` | `ConceitoMudouDeEstado`, `ConceitoReativado`, identificador, consulta e comandos de conceito (propor, aprovar, descartar; ADR 0025) | nada de outros contextos |
| **Prática** | Cards, agenda, sessões, tentativas, plano da semana | DDD tático: agregados `Card`, `Sessao`, `Tentativa` | `RevisaoRegistrada`, `TentativaRegistrada` | identificador e estado do conceito; comandos de conceito, para decidir conceito e cards juntos (Conhecimento, ADR 0025) |
| **Avaliação** | Domínio por conceito, calibração, gargalos, prontidão, previsão, relatórios, política de avaliação | Lado de leitura (CQRS leve), sem agregados | consultas de fraqueza, prontidão e plano | eventos de Prática e de Conhecimento, para manter modelos de leitura próprios |
| **Ingestão** | Cursos, materiais, ementa, despejo, importação, deduplicação | Pipeline com aprovação humana | `ConceitoPropostoAprovado` | identificador de conceito e pedido de criação (Conhecimento) |

## Regras de fronteira

1. Dentro de um contexto: `adaptadores` → `aplicacao` → `dominio`; nunca o contrário.
2. Entre contextos: só se importa `contratos` do outro. Nunca `dominio`, `aplicacao` nem `adaptadores`.
3. `contratos` e `compartilhado` só usam stdlib e `compartilhado`; não importam camada de contexto.
4. Ligação em tempo de execução (quem implementa um contrato de consulta ou comando de outro contexto) acontece só em `plataforma`.
5. Eventos de domínio viajam em processo; a projeção para o Neo4j sai por outbox.

Tudo isso é verificado por `.importlinter` (ver ADR 0004).

## Quem fala com quem

```
Ingestão ──pede criação / lê conceito──▶ Conhecimento ◀──lê/comanda conceito── Prática
                                              │                                  │
                                       eventos (contratos)               eventos (contratos)
                                              └──────────▶ Avaliação ◀───────────┘
                                                (modelos de leitura próprios)
```

Setas apontam para quem é consultado ou escuta. Avaliação nunca escreve nos outros contextos.

## Desvio consciente do briefing

A seção 5.2 diz que Avaliação usa "consultas diretas". Ler as tabelas de Prática e de Conhecimento direto derrubaria a fronteira entre contextos. Proposta (ADR 0005): Avaliação mantém modelos de leitura próprios, alimentados pelos eventos publicados. O efeito para o Rafael é o mesmo; a diferença é que o import-linter consegue garantir o isolamento.
