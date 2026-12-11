# 0041 — Pôr no ar no notebook (fatia 7)

- **Status:** Aceita (2026-12-10) · **Data:** 2026-12-10 · **Origem:** ADR 0016 (hospedagem opção A), ADR 0022 (Neon), ADR 0026 (endereço público), ADR 0037; plano da fatia 7 aprovado pelo Rafael em 2026-12-09

## Contexto
A opção A (ADR 0016) põe a API e o MCP no notebook. Hoje eles sobem à mão, de dentro de uma conversa com o agente, e saem do ar quando a conversa fecha ou o notebook reinicia (aconteceu em 2026-12-08 e em 2026-12-09). O banco é o do Docker, sem cópia automática. E a pasta onde o agente trabalha é a mesma que serve o app: um ramo pela metade ou uma migração nova derrubaria o que o Rafael usa.

## Decisão
1. **Produção separada.** A cópia de produção fica em `C:\Estudos\`: `app` (clone da `main`), `config\ambiente.env`, `python` e `logs`. Só muda com `scripts/atualizar.py`, que só avança para a `main` e para e religa o serviço da API. A pasta de trabalho é só de desenvolvimento, com o banco do Docker; desenvolvimento e testes nunca apontam para o banco de produção.
2. **Configuração e senhas** ficam em `ambiente.env`, fora do repositório, legível só pelo Rafael, pelo administrador e pela conta do serviço da API. Senha nunca vai para o chat nem para o Git.
3. **Banco de produção: Neon**, região São Paulo, Postgres 18 (a versão com que o projeto foi criado); os testes de integração rodam no 18. Os dados do Docker vão para o Neon com `pg_dump` e `pg_restore`, com as contagens conferidas.
4. **Cópia diária** (`pg_dump` em formato custom) para o Cloudflare R2, por uma tarefa agendada do Windows ao meio-dia (ou assim que o notebook ligar), mesmo sem ninguém logado e sem guardar a senha do Windows (S4U): ficam as 30 últimas e a primeira de cada mês, sem prazo; nada antigo é apagado antes de a cópia nova estar guardada. A etapa só termina depois de restaurar uma cópia vinda do R2 num Postgres descartável e conferir as contagens.
5. **Serviços do Windows:** `estudos-api` e `estudos-tunel`, os dois pelo WinSW 2.12.0, com início automático atrasado e reinício se caírem, instalados por `scripts/windows/instalar.cmd`. Cada um tem conta própria sem senha (`NT SERVICE\...`) e lê só o que é dele: a API lê `ambiente.env`; o túnel, só a configuração e a credencial dele em `config\tunel`. O Rafael pode parar e ligar os serviços sem ser administrador, para `atualizar.py` funcionar. Na tomada, o notebook não suspende, nem ao fechar a tampa.
6. **Aviso de queda:** o notebook envia um sinal periódico ao healthchecks.io depois de conferir `/api/saude` e a conexão do túnel; a cópia diária manda o dela. O sinal não consulta o banco: o plano grátis do Neon dorme após 5 minutos e limita as horas de computação por mês. Visitar o endereço público não serve, porque o Access responde mesmo com o notebook desligado.
7. **Muda o momento da ADR 0037:** a confiança antes de revelar entra logo depois da fatia 7, ainda na F1, e não antes dela.

## Fora desta fatia
O Neo4j (F3) e a exportação completa em JSON/CSV (requisito do briefing, seção 8, sem fase marcada).

## Consequências
- Com o notebook desligado ou sem rede, o app e o MCP ficam fora do ar. Nada se perde: os dados estão no Neon e as cópias no R2.
- Atualizar é um ato deliberado. A migração nova roda contra o banco de produção, então a atualização passa a fazer uma cópia antes (a partir da etapa 3).
- As dependências da produção são copiadas, e não ligadas ao cache do `uv` (`UV_LINK_MODE=copy`): uma ligação carrega as permissões do arquivo que está no cache.
- O WinSW é um programa de terceiros sem assinatura digital. O instalador só aceita o arquivo da versão oficial, conferido pelo SHA-256; trocar de versão é trocar esse número.
- A medir nos primeiros dias: a demora da primeira resposta depois de um tempo parado (o Neon acorda) e o consumo mensal de computação do Neon.

## Alternativas descartadas
Servir da pasta de trabalho (instável); manter o Postgres do Docker em produção (o Docker Desktop só sobe depois do login e não volta sozinho); monitor que só visita o endereço; `cloudflared service install` (o túnel rodaria como `SYSTEM`, com privilégio demais, e a configuração ficaria fora do repositório).
