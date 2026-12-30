# 0068 — O notebook não dorme sozinho nem na bateria

- **Status:** Proposta · **Data:** 2026-12-29 · **Origem:** pedido do Rafael em 2026-12-29, por causa das quedas; amplia o item 5 da ADR 0041, que só cuidava do notebook na tomada

## Contexto
Em 2026-12-29 o Sabiá ficou fora do ar por cerca de seis horas pela manhã e quase cinco à tarde. Os serviços não falharam: o Windows dormiu.

O registro de energia mostra o carregador sumindo e voltando a cada poucos segundos. Na bateria, o Windows suspendia depois de 20 minutos sem uso. Com a tela apagada havia mais tempo que isso, bastava o carregador falhar por um instante para ele dormir, e a volta da tomada não o acordava.

## Decisão
1. **O notebook não suspende sozinho por falta de uso, nem na bateria**, e a rede continua ligada com a tela apagada.
2. **Fechar a tampa na bateria continua suspendendo**, para o notebook não ficar ligado dentro da mochila.
3. O instalador dos serviços aplica isto.

## Consequências
- Longe da tomada e com a tampa aberta, a bateria acaba mais rápido. É preciso fechar a tampa ou mandar suspender.
- Com a tampa fechada, uma falha do carregador ainda pode fazer o Windows dormir.
- Não conserta o carregador, e não protege de queda de internet, de energia longa ou de reinício. Isso só se resolve com a ADR 0065.
