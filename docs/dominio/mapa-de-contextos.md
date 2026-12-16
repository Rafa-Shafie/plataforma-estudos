# Mapa de contextos

Fonte: briefing seção 5.2, adendo v1.2 e ADRs 0003, 0005 e 0039. Há código em Conhecimento, Prática, Ingestão e Avaliação (o Progresso, ADR 0049, e o caderno de erros, ADR 0054); o Currículo começa na F3a.

## Os cinco contextos

| Contexto | Responsabilidade | Modelo | Publica (contratos) | Consome |
|---|---|---|---|---|
| **Conhecimento** | Conceitos, áreas, eixos, relações, situação e estado de revisão; fila de aprendizado (ADR 0047) | DDD tático: agregado `Conceito` | `ConceitoMudouDeEstado`, `ConceitoReativado`, identificador, consulta (com busca) e comandos de conceito (propor, aprovar, descartar; ADR 0025) | nada de outros contextos |
| **Prática** | Cards, agenda, sessões, tentativas, dúvidas, plano da semana | DDD tático: agregados `Card`, `Sessao`, `Tentativa` | `RevisaoRegistrada`, `RevisaoDesfeita`, `TentativaConfirmada`, `TentativaAnulada`, `ComandosDeCards` (propor; ADR 0029) | identificador e situação do conceito; comandos de conceito, para decidir conceito e cards juntos (ADR 0025) |
| **Avaliação** | Domínio e nível de evidência por conceito, calibração, padrões de erro, gargalos, metas, prontidão, previsão, relatórios, política de avaliação | Lado de leitura (CQRS leve), sem agregados | consultas de fraqueza, prontidão e plano | eventos de Prática, Conhecimento e Currículo, para manter modelos de leitura próprios |
| **Ingestão** | Processos de entrada: despejo, importação de PDF, leitura de artigo, decomposição de projeto, deduplicação | Pipeline com aprovação humana | nada por enquanto | consulta e comandos de conceito (Conhecimento) e comandos de card (Prática) |
| **Currículo** (F3a) | Cursos, ementa, tema e módulo, nível-alvo, grade e semestres, prazos e notas, projetos e artigos como fontes, ligação módulo ↔ conceito | A definir na F3a | consulta de cursos e estrutura; eventos de nota e prazo | identificador e consulta de conceito (Conhecimento) |

## Regras de fronteira

1. Dentro de um contexto: `adaptadores` → `aplicacao` → `dominio`; nunca o contrário.
2. Entre contextos: só se importa `contratos` do outro. Nunca `dominio`, `aplicacao` nem `adaptadores`.
3. `contratos` e `compartilhado` só usam stdlib e `compartilhado`; não importam camada de contexto.
4. Ligação em tempo de execução (quem implementa um contrato de consulta ou comando de outro contexto) acontece só em `plataforma`.
5. Eventos de domínio viajam em processo; a projeção para o Neo4j sai por outbox, que também guarda o histórico (ADR 0038).

Tudo isso é verificado por `.importlinter` (ver ADR 0004). O Currículo entra nele quando o pacote for criado, na F3a.

## Quem fala com quem

```
Ingestão  ──consulta e comanda conceito──▶ Conhecimento
Ingestão  ──propõe cards──────────────────▶ Prática
Prática   ──consulta e comanda conceito──▶ Conhecimento
Currículo ──consulta conceito─────────────▶ Conhecimento      (F3a)

Conhecimento, Prática e Currículo ──eventos──▶ Avaliação (modelos de leitura próprios)
```

Setas apontam para quem é consultado ou escuta. Avaliação nunca escreve nos outros contextos.

## Desvio consciente do briefing

A seção 5.2 diz que Avaliação usa "consultas diretas". Ler as tabelas de Prática e de Conhecimento direto derrubaria a fronteira entre contextos. Proposta (ADR 0005): Avaliação mantém modelos de leitura próprios, alimentados pelos eventos publicados. O efeito para o Rafael é o mesmo; a diferença é que o import-linter consegue garantir o isolamento.
