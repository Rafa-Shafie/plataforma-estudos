# 0058 — Escolha entre modo claro e escuro

- **Status:** Proposta · **Data:** 2026-12-21 · **Origem:** pedido do Rafael ("coloque o modo claro também"), depois do novo visual (ADR 0057)

## Contexto

A ADR 0057 fez o tema seguir o do aparelho. O iPhone do Rafael fica no escuro, então ele só via o Sabiá escuro, e o template foi desenhado no claro.

## Decisão

1. Um botão no topo (sol ou lua, ao lado do "?") troca entre claro e escuro. No notebook ele fica no menu lateral.
2. A escolha fica guardada no próprio aparelho (`localStorage`), não no servidor: é preferência de tela, não dado de estudo. Sem escolha guardada, vale o tema do aparelho, como antes.
3. As cores dos dois temas são as da ADR 0057; nada muda nelas.

## Consequências

- Cada aparelho guarda a sua escolha: trocar no iPhone não muda o notebook.
- Nenhuma mudança na API nem no banco.
