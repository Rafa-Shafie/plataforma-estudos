# 0018 — Notas de revisão e limite diário de cards novos

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seções 0 (dívida de revisão) e 6 (F1); decisão do Rafael

## Contexto
A F1 entrega a revisão de cards com FSRS. O orçamento diário completo e as metas por importância só chegam na F3 (ADR 0013), mas a F1 precisa de um limite simples para não criar dívida de revisão desde o início.

## Decisão
- **Quatro notas** por revisão: *errei*, *difícil*, *bom*, *fácil*. Elas correspondem às quatro notas do FSRS (Again, Hard, Good, Easy) e são um tipo do domínio de Prática, independente da biblioteca: o adaptador do FSRS faz a tradução (ADR 0007).
- **Limite de 10 cards novos por dia**, como parâmetro de configuração (não constante no código), contado por dia local do Rafael. Vale como provisório até o orçamento da F3, que o substitui.
- A confiança marcada antes de revelar a resposta continua fora da F1; entra na F2 junto com a tentativa.
- O "dia" do limite usa o fuso do Rafael e a porta `Relogio` (ADR 0004).

## Consequências
- Cada revisão custa uma decisão de quatro opções; a interface precisa deixar claro o que cada botão significa, com o "por que isso?" opcional (ADR 0009).
- Mudar o limite é configuração, sem ADR nova. Trocar o número de notas exigiria ADR nova, porque muda o dado guardado.
- Cards vencidos nunca são cortados pelo limite: o limite vale só para cards novos.
