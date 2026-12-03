# 0024 — PWA da F1: revisão e aprovação

- **Status:** Aceita (2026-12-03) · **Data:** 2026-12-03 · **Origem:** ADR 0017 (PWA em React + Vite), ADR 0019 (aprovação) e ADR 0023 (API REST); decisões do Rafael na conversa de 2026-12-03

## Contexto
A F1 precisa de uma PWA mínima para revisar todo dia e para aprovar o que a IA propõe. A fatia 5 entrega isso em duas partes: **5a**, a revisão do dia; **5b**, a tela de aprovação.

## Decisão
- **Projeto em `web/`**, com React, Vite e TypeScript e o plugin de PWA do Vite. Os tipos da API são **gerados** de `docs/api/openapi.json` (`openapi-typescript`) e as chamadas usam `openapi-fetch`; um teste do front falha se os tipos gerados ficarem atrás do esquema.
- **Travas do front:** ESLint, `tsc` (strict), Prettier e Vitest, reunidos em `npm run verificar`. Roda num job próprio do GitHub Actions (ADR 0017). Dependências com lockfile versionado.
- **Em produção, a API entrega o app** compilado (`web/dist`) na raiz, para continuar com um processo só (ADR 0016). Em desenvolvimento são dois processos: a API e o Vite, que repassa `/api` para ela.
- **Revisão:** a tela mostra a frente; "mostrar resposta" (ou a barra de espaço) revela o verso e as quatro notas (teclas 1 a 4). Cada nota é gravada antes de passar ao próximo card.
- **"Errei" volta na mesma sessão, como no Anki.** Quando a fila acaba, a PWA pede a sessão de novo. Quem decide o que ainda vence hoje é o servidor: a sessão informa quantos cards **ainda vencem hoje** e quando vence o primeiro (`aguardando` e `proximo_vencimento`). Com cards aguardando, a PWA mostra "1 card volta em 6 min" e busca de novo nessa hora; sem nenhum, encerra o dia.
- **Aprovação (5b):** editar só enquanto proposto (conceito: nome e área; card: frente e verso). "Aprovar o conceito e todos os cards dele" é um caso de uso único, numa transação.
- **Fora da F1:** mostrar o intervalo de cada nota nos botões; desfazer a última resposta.
- **iPhone:** instalar e usar no celular exige HTTPS e endereço público, que chegam na fatia 7 (Cloudflare). Até lá a PWA roda no notebook.

## Consequências
- A regra continua no servidor: a PWA não sabe o que é "dia de estudo" nem calcula agenda; ela só exibe e envia.
- O job do front entra no GitHub Actions; para ele também bloquear o merge, o Rafael precisa marcá-lo como obrigatório na proteção da `main` (pela tela do GitHub).
- Segundo ecossistema (Node) no projeto: versão do Node fixada em `web/.nvmrc` e no CI.
