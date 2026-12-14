# 0050 — Descartar um item da fila de aprendizado

- **Status:** Aceita (2026-12-14) · **Data:** 2026-12-14 · **Origem:** pedido do Rafael em 2026-12-13
- **Muda:** a ADR 0047 (deixava remover item de fora: "item indesejado se adia")

## Contexto
O assistente registrou na fila assuntos que o Rafael não quer estudar, e não havia como tirá-los. Adiar não resolve: o item continua à vista e diz "um dia", quando a resposta é "não".

## Decisão
1. **Descartar, não apagar.** O item ganha a data do descarte (`descartado_em`). Sai da fila, fica guardado e pode ser restaurado com a prioridade e o andamento que tinha. Não é um quinto andamento.
2. **Só o Rafael descarta e restaura, pela PWA**, com confirmação e "Desfazer" logo depois. Não há ferramenta MCP para isso.
3. **O descartado não volta sozinho.** Registrar o mesmo nome (pela comparação da ADR 0047) dá o desfecho `descartado`: nada é criado nem reaberto, mesmo com "aprofundar", em outra área ou com "confirmo que é diferente". Nome só parecido continua pedindo confirmação, como antes.
4. **O assistente fica sabendo antes.** A consulta da fila lista, à parte, nome e área dos descartados.

## Consequências
- Migração 0009: coluna nova, vazia nos itens que já existem.
- O servidor não reconhece sinônimo: um descartado registrado com outras palavras entra de novo. A lista do ponto 4 reduz o risco, não o elimina.
- Um assunto descartado que o Rafael passe a querer volta só pelo "Restaurar".
- O conector de cada assistente precisa ser atualizado para ler o desfecho e a lista novos.

## Alternativas descartadas
- Apagar de vez: o assistente registraria o mesmo assunto de novo sem saber da recusa.
- Um andamento "descartado": ao restaurar, o andamento anterior se perderia.
- Ferramenta MCP de descarte: o assistente passaria a decidir o que sai da fila.
