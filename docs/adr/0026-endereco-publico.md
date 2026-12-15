# 0026 — Endereço público: dois subdomínios de um domínio próprio

- **Status:** Aceita (2026-12-05) · **Data:** 2026-12-05 · **Origem:** ADR 0016 (hospedagem opção A), ADR 0023 (API sem login até a fatia 7) e ADR 0024 (PWA no iPhone); decisão do Rafael com o Claude do projeto em 2026-12-05

## Contexto
A opção A (ADR 0016) põe a API e o MCP no notebook, atrás do Cloudflare Tunnel e do Access. Falta um endereço público: o Tunnel com endereço fixo e o Access precisam de um domínio com o DNS no Cloudflare. Sem ele, o iPhone não alcança a PWA (que também precisa de HTTPS para instalar), e o ChatGPT e o Claude não alcançam o MCP, porque chamam o servidor a partir da nuvem deles. O briefing pede custo recorrente zero e nada exposto sem login.

O Rafael já tem um domínio próprio (o do portfólio), com o DNS no Cloudflare. Neste repositório público ele aparece como `exemplo.com`: o endereço real é configuração de quem hospeda, não está no código nem na documentação.

## Decisão
- **Dois subdomínios do domínio próprio (aqui, `exemplo.com`)**, de um nível só, para caberem no certificado grátis do Cloudflare:
  - `estudos.exemplo.com`: a PWA e a API REST, com o login do Access no navegador.
  - `estudos-mcp.exemplo.com`: o servidor MCP, com o OAuth gerenciado do Access (Managed OAuth, em beta, com registro dinâmico de cliente).
- **O servidor valida o JWT que o Access assina** em cada requisição, nos dois endereços; não confia só no túnel (como a ADR 0023 previa).
- **Custo:** nenhum a mais. A renovação do domínio já é custo do portfólio, então o "custo recorrente zero" continua valendo.
- **A hospedagem da ADR 0016 não muda:** Tunnel nomeado e Access, como previsto.
- O Cloudflare exige forma de pagamento cadastrada para o Zero Trust Free (e, provavelmente, para o R2), sem cobrança.

## Testes antes de construir o MCP (fatia 6)
Com um MCP mínimo atrás do túnel, cuja ferramenta de escrita não grava nada de verdade:
1. O ChatGPT Plus conecta e executa uma ferramenta de **escrita**.
2. O Claude conecta.
3. Os dois funcionam no iPhone.
4. A PWA instala no iPhone atrás do Access.

O resultado é registrado aqui; se mudar a decisão, numa ADR nova.

## Resultado dos testes (2026-12-07)
Os quatro passaram. A decisão não muda e o plano B não foi preciso.

1. O ChatGPT (web) conectou e executou a ferramenta de escrita.
2. O Claude (web) conectou. A falha relatada em anthropics/claude-ai-mcp#410 não se repetiu.
3. No iPhone, os apps do ChatGPT e do Claude chamaram a ferramenta, sem adicionar o conector de novo.
4. A PWA foi para a Tela de Início com o nome "Estudos", abre em tela cheia e, fechada e reaberta, não pediu login de novo. O vencimento da sessão do Access não foi testado.

O que se aprendeu para a fatia 6:
- Toda chamada ao MCP chegou com o cabeçalho `Cf-Access-Jwt-Assertion`: emissor é o domínio da equipe no Zero Trust, a audiência é a aplicação do MCP no Access, e o token vale cerca de 15 minutos.
- O método de login das duas aplicações é o código por e-mail (One-time PIN). Com o método "Cloudflare", a tela pedia chave de segurança.

## Plano B
- Se o ChatGPT falhar no Managed OAuth: o MCP faz o próprio OAuth, com o Access em *bypass* só no endereço do MCP; ou o MCP fica só no Claude.
- Se o portfólio trocar de domínio: um `.com.br` próprio (cerca de R$ 40 por ano).

## Consequências
- O túnel e o Access, que eram da fatia 7, sobem no começo da fatia 6, à mão (sem serviço do Windows), para os testes. Serviço do Windows, backup e monitor continuam na fatia 7.
- Os endereços entram por configuração (variável de ambiente), não no código.
- Se vier o plano B, o OAuth próprio é código de segurança nosso: precisa de ADR e testes próprios.

## Alternativas consideradas
Comprar um domínio novo, seguir sem domínio (Tailscale, ngrok, túnel rápido do Cloudflare) ou adiar tudo para o notebook. O subdomínio atende à opção A como está, sem custo novo.
