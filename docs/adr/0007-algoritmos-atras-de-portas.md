# 0007 — Algoritmos atrás de portas

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 4 (stack) e seção 7 (itens 5 e 7)

## Contexto
FSRS, BKT, Elo e o previsor de nota são escolhas que podem mudar com os dados do Rafael. A regra de negócio não pode depender de uma biblioteca.

## Decisão
- `Agendador` (FSRS, em Prática), `EstimadorDeDominio` (BKT por conceito + rating Elo da dificuldade dos itens, em Avaliação) e `PrevisorDeNota` (Avaliação) são **portas** em `aplicacao/portas.py`; as bibliotecas vivem só em `adaptadores/saida`.
- Cada porta tem um adaptador de referência simples e testes de propriedade (Hypothesis) contra a porta, não contra a biblioteca.
- **Elo no lugar de TRI:** TRI exige muitos respondentes por item; com um usuário só, não se sustenta.
- O otimizador do FSRS no histórico próprio e a recalibração do previsor são adaptadores novos na F6, sem tocar o núcleo.

## Consequências
- Trocar de algoritmo não exige mexer em casos de uso nem em domínio.
- Um modelo por métrica; comparações entre modelos só na F6 (evita a "toca de coelho" científica).
- O estado interno do algoritmo (ex.: parâmetros do FSRS por card) é guardado pelo adaptador/repositório, com formato versionado.
