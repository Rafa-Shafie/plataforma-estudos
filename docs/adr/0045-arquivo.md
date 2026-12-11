# 0045 — Arquivo: guardar o que não está sendo estudado

- **Status:** Aceita (2026-12-11) · **Data:** 2026-12-11 · **Origem:** pedido do Rafael em 2026-12-11, com o plano aprovado na conversa

## Contexto
Os cards de estrutura de dados vieram das ementas, não do que o Rafael está estudando. Na revisão, desanimam; na aba Aprovar, escondem o que interessa. Ele quer tirar essa parte da frente e voltar a ela depois. Nada pode ser apagado.

## Decisão
- **Arquiva-se por área**, uma ou várias de uma vez, só pela PWA. Nenhuma ferramenta do MCP arquiva.
- Arquivado é uma **marca no card, à parte da situação**: proposto, ativo e suspenso continuam sendo o que eram.
- Card arquivado não aparece na revisão, na aba Aprovar, nos suspensos, na automação nem nas contagens (só em "arquivados"), e não pode ser respondido, aprovado, editado, descartado nem suspenso.
- Ele **continua contando para não repetir**: um assistente não recria o mesmo card.
- **Trazer de volta**, também por área: cada card volta à situação que tinha, e os já respondidos recomeçam como novos. As revisões antigas ficam no histórico.
- Card novo num conceito arquivado entra normalmente: arquivar guarda cards, não proíbe o assunto.
- Um conceito com cards no Arquivo não pode ser descartado.

## Consequências
- Trazendo muitos de uma vez, os antigos passam à frente dos novos mais recentes (a fila é por criação), no limite de cada dia.
- Mais uma coluna em `pratica.card`.

## Alternativas descartadas
- Descartar: não tem volta.
- Aprovar e suspender: registraria como aprovado o que o Rafael nunca viu.
- Arquivar o conceito, em Conhecimento: a Prática teria de filtrar por um estado de outro contexto, e o assunto não receberia card novo.
