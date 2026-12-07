# 0028 — O login do MCP só vale para o MCP

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** ADR 0026 (dois endereços) e testes da fatia 6a; não está no adendo

## Contexto
A API e o MCP rodam no mesmo programa, e os dois endereços chegam a ele. O Access manda um comprovante assinado (JWT) com a marca (AUD) da aplicação; nos testes de 2026-12-07 todas as chamadas do ChatGPT e do Claude chegaram com ele. Conferir apenas "há um login válido" deixaria o login do conector chamar as rotas de aprovação.

## Decisão
- O servidor valida o JWT do Access em todo pedido que chega por endereço público: assinatura (chaves publicadas pela equipe, escolhidas pelo `kid`), emissor, validade e AUD.
- **O AUD do MCP só abre `/mcp`; o AUD da PWA só abre a PWA e `/api`.**
- **Falha fechada:** pedido por endereço público sem comprovante válido é recusado, inclusive quando a validação não está configurada. Pedido local (`127.0.0.1`) segue sem login, como na ADR 0023.
- Defesa a mais: no endereço do MCP, o túnel só encaminha `/mcp`.
- Equipe, AUDs e endereços entram por variáveis de ambiente (`ESTUDOS_ACCESS_*`), nunca no código.

## Consequências
- "O MCP nunca aprova" (ADR 0027) vale também para quem tiver o login do conector.
- Trocar o nome da equipe ou recriar uma aplicação no Cloudflare exige atualizar a configuração.
- Os testes geram as próprias chaves; nenhuma chave real entra no repositório.
