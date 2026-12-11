# 0044 — O Sabiá no ecossistema: fornece evidência; rotina e saúde ficam fora

- **Status:** Aceita (2026-12-11) · **Data:** 2026-12-11 · **Origem:** pedido do Rafael em 2026-12-10 (Dot, Duet, rotina adaptativa e saúde)

## Contexto
O Rafael usa outros assistentes para rotina, projetos e saúde. A rotina adaptativa precisa saber o que foi planejado e o que foi feito, e há dados de saúde a consolidar. O Sabiá é o único dos sistemas dele com servidor e banco no ar, e seria o lugar fácil para pôr tudo.

## Decisão
- O Sabiá é a fonte do **aprendizado**. Para os assistentes ele entrega evidência (ids, instantes, contagens) e recebe propostas de conteúdo.
- O **histórico de rotina** (planejado × feito, motivos, versões do plano) fica fora: é do Dot, numa planilha privada. Nenhum serviço novo.
- **Saúde não entra no Sabiá:** nem no banco, nem no servidor, nem nos cards. O contrato proposto está em `docs/integracoes/saude-atalhos.md`.
- A plataforma **não calcula duração** de estudo, nem para servir à rotina.
- `resumo_de_estudo` passa a contar quantos cards entraram na revisão no período, separando os que a política aprovou dos que o Rafael aprovou (estende a ADR 0043).

## Consequências
- O Sabiá não cresce para virar um painel pessoal, e uma falha nele não derruba a rotina nem a saúde.
- A rotina depende de o Dot conseguir ler o MCP e escrever na planilha, o que ainda não foi testado.
- Sem duração, a rotina só registra tempo real quando outra fonte tiver.

## Alternativas descartadas
- Um módulo de rotina no Sabiá: mistura responsabilidades e faz o Rafael manter mais um sistema.
- Receber saúde no mesmo servidor, com outro banco: dados sensíveis passariam a viver no processo que está exposto aos assistentes.
