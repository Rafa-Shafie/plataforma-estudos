# 0021 — Agendador FSRS: configuração e dados guardados

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 4 (agendamento); ADR 0007

## Contexto
O FSRS é a biblioteca de revisão espaçada escolhida (ADR 0007), e deve ficar atrás da porta `Agendador`. A biblioteca tem escolhas que afetam o resultado e o que é guardado no banco.

## Decisão
- O adaptador `AgendadorFsrs` (em `pratica/adaptadores/saida`) é o **único** lugar que importa `fsrs`. O import-linter e o sentinela garantem isso.
- **As quatro notas** do Rafael (ADR 0018) viram as quatro notas da biblioteca: errei → *Again*, difícil → *Hard*, bom → *Good*, fácil → *Easy*.
- **Retenção desejada** é parâmetro obrigatório, sem valor padrão no código: é configuração do Rafael (hoje 90%) e passa a variar por importância na F3 (ADR 0013).
- **Passos de minutos** (aprender: 1 min e 10 min; reaprender depois de errar: 10 min) e **intervalo máximo** (36.500 dias) usam os valores da biblioteca e podem ser configurados.
- **Variação aleatória dos intervalos desligada por padrão.** A biblioteca pode espalhar um pouco os vencimentos com um sorteio; deixamos desligada para a agenda ser previsível e testável, e é uma opção ligável.
- **Dados guardados:** o estado do card na biblioteca vai como texto JSON dentro da agenda (`dados_do_algoritmo`), com um **identificador de formato** (`fsrs-6`). O adaptador recusa formato desconhecido ou dado corrompido, em vez de agendar errado. Trocar de algoritmo ou de formato exige migrar esses dados, e o identificador é o que torna isso detectável.
- **Tempo:** a biblioteca exige instantes em UTC e, num card novo, olha o relógio do sistema. O adaptador converte os instantes e fixa o instante inicial explicitamente, sem tocar no relógio.
- A agenda só é "por dia" (ADR 0020) enquanto o card está na fase de revisão da biblioteca; nos passos de minutos é "por hora".

## Consequências
- Testes de propriedade (Hypothesis) no adaptador: a próxima revisão é sempre no futuro; só acertar nunca encurta o intervalo; nota melhor nunca gera intervalo menor; as mesmas respostas dão a mesma agenda.
- A otimização dos parâmetros do FSRS com o histórico do Rafael (F6) é um adaptador novo; as `Revisao` já guardam o histórico necessário.
- A biblioteca `fsrs` passa a ser dependência do projeto (a otimização, que exige `torch`, não é instalada).
