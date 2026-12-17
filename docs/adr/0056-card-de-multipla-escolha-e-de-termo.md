# 0056 — Card de múltipla escolha e card de termo

- **Status:** Proposta · **Data:** 2026-12-17 · **Origem:** briefing (F2); adendo v1.2; ADR 0019 e 0036; plano aprovado pelo Rafael em 2026-12-17

## Contexto
Hoje todo card é pergunta e resposta. A ADR 0036 prevê, para a F2, `multipla_escolha` e `termo`. Quase tudo no sistema lê o card como frente e verso: conferência, lista de repetidos, aprovação, arquivo, progresso.

## Decisão
1. **Todo card continua tendo `frente` e `verso`.** Os tipos novos só acrescentam campos. Assim nada que lê frente e verso precisa mudar, e a conferência por um segundo modelo continua corrigindo texto.
2. **Múltipla escolha:** `frente` é o enunciado; `verso` é a explicação da resposta certa; mais 3 a 5 `alternativas` (sem repetir) e a posição da `correta`. Só vale questão escrita pelo Rafael ou pela IA, **nunca copiada de lista, simulado ou prova** (ADR 0036).
3. **Termo:** `frente` é a palavra de mecanismo; `verso` é **o que é**; mais `como_funciona` e `onde_aparece`. Os três textos são obrigatórios. O teste é explicar, nunca reconhecer (glossário).
4. **Na revisão (múltipla escolha):** o enunciado e as alternativas aparecem numa ordem embaralhada que muda de um dia para o outro. Tocar numa alternativa mostra a resposta, marca a escolhida e a certa e **recomenda** o botão "Errei" se errou ou se pulou. Quem decide a nota continua sendo o Rafael.
5. **Na revisão (termo):** a frente mostra a palavra. "Mostrar resposta" revela as três camadas de uma vez, cada uma com o seu título.
6. **O agendamento (FSRS) trata todos os tipos igual:** um card, uma nota, um intervalo.
7. **Quem cria:** assistentes, pelo MCP (`propor_cards` e `registrar_despejo`). O formulário de "adicionar card" da PWA continua só de pergunta e resposta. Na aprovação e em "Fora da revisão", o Rafael vê e **edita** os tipos novos; na página do conceito ele os vê, com a resposta escondida até pedir.
8. **Sem migração:** o banco já guarda o tipo e o conteúdo como texto e JSON.

## Consequências
- A tela de aprovação, a conferência e o MCP carregam o tipo e os campos extras (`detalhes`).
- Corrigir o texto de um card de termo pela conferência muda `frente` e `verso` ("o que é"); as outras camadas ficam como estavam.
- Se um dia o Rafael quiser criar esses tipos à mão na PWA, é uma ADR curta nova.
