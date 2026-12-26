# 0063 — Tela de início depois do login

- **Status:** Aceita (2026-12-26) · **Data:** 2026-12-26 · **Origem:** pedido do Rafael em 2026-12-26; muda o ponto 5 da ADR 0057

## Contexto
A ADR 0057 deixou a tela de entrada para quando o Sabiá tiver login próprio, na nuvem. O Rafael quer vê-la já: entra pelo código do Cloudflare Access e cai direto na revisão, sem a tela que aprovou no desenho.

## Decisão
1. A PWA abre numa **tela de início**: o painel azul com a marca, "Bem-vindo de volta" e um botão **Entrar**, que leva ao app. No celular o azul fica em cima; no notebook, ocupa metade da tela.
2. **Não é login.** Quem confere a identidade continua sendo o Access (ADR 0028). Os passos de e-mail e código do desenho não entram.
3. Aparece **uma vez a cada vez que o app é aberto**. Trocar de aba ou recarregar não a traz de volta.

## Consequências
- Um toque a mais para chegar à revisão.
- A tela de entrar com e-mail e código continua esperando o login próprio.

## Alternativas descartadas
- Mudar a página de login do Cloudflare: ela é deles, e só aceita logo, cores e textos.
- Mostrar só logo depois de um login novo: a PWA não sabe quando o login aconteceu.
