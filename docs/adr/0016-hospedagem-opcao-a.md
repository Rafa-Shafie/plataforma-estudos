# 0016 — Hospedagem opção A com plano de saída

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** briefing, seção 0 (hospedagem), seções 5.7 e 8 e seção 7 (item 11)

## Contexto
Custo zero recorrente, dados de uma vida e um usuário só. A Oracle Always Free foi descartada (limites cortados sem aviso e recolhimento de instâncias ociosas).

## Decisão
- **Opção A:** API (com o MCP) no notebook como serviço do Windows (WinSW ou NSSM), `cloudflared` como serviço, Cloudflare Tunnel e Access; Postgres no Neon; Neo4j no AuraDB Free; backup diário (`pg_dump`) no R2; monitor externo de disponibilidade.
- Migra para a VPS da Cifra (opção C) quando ela existir. Para isso: tudo em Docker no desenvolvimento, Postgres como verdade, configuração por variáveis de ambiente.
- Durabilidade: backup com **restauração testada**, exportação completa em JSON/CSV e Neo4j reconstruível do Postgres.
- Privacidade: guardar só conceito, acerto, tipo de erro e confiança; fotos de prova e enunciados ficam fora do armazenamento.
- Os scripts de instalação (serviço, túnel, Access, backup) são entregues na **F1**.

## Consequências
- Notebook desligado derruba o acesso, mas nada se perde (dados na nuvem); o monitor avisa no celular.
- Latência: medir o despertar do Neon, pois "responder um card deve parecer instantâneo".
- Nada do código de domínio ou aplicação depende da hospedagem.
