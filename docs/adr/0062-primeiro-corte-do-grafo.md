# 0062 — Primeiro corte do grafo (F3b): pré-requisitos, nível de evidência e aquecimento

- **Status:** Aceita (2026-12-23) · **Data:** 2026-12-23 · **Origem:** pedido do Rafael em 2026-12-23; detalha a F3b do adendo v1.2 e as ADRs 0012, 0013 e 0033

## Contexto
A F3b do adendo junta relações entre conceitos, BKT e Elo, estados automáticos, sondagem, aquecimento, orçamento, metas por importância, zoom e Neo4j. Ela fica pronta quando o aquecimento puxa os pré-requisitos certos e o mapa mostra "não testado" e gargalos.

Em 2026-12-23 há 46 revisões no histórico e 42 cards ativos. Não dá para estimar domínio com isso, e um número calculado assim enganaria (ADR 0009). O que já dá para fazer é ligar os conceitos, dizer o que nunca foi testado e usar as ligações na revisão.

## Decisão

### Relação entre conceitos
1. **Só pré-requisito** ("A precisa de B"). É a única relação que muda o que a plataforma faz. "Parte de", "relacionado", "ponte" e "explica" entram quando tiverem uso.
2. A relação é do Conhecimento, entre conceitos não descartados. Um conceito não precisa de si mesmo, direta nem indiretamente: a plataforma recusa o ciclo.
3. **O assistente liga e a ligação entra direto.** Duas ferramentas do MCP: `registrar_prerequisitos` e `consultar_prerequisitos`. O Rafael liga e tira pela tela do conceito, com volta; o que ele tirou o assistente não recria. Como nas ADRs 0060 e 0061, diverge do adendo (tudo nasce proposto): uma ligação errada não apaga nada nem muda agenda já calculada.
4. Fica no Postgres. **Sem Neo4j neste corte:** com centenas de conceitos, consulta recursiva basta (briefing, seção 4).

### Nível de evidência
5. Calculado na Avaliação a partir das respostas não anuladas e das tentativas confirmadas. Nunca é um campo do conceito (ADR 0033).
   - **não testado:** nenhuma;
   - **pouca evidência:** há alguma, mas ainda não é firme;
   - **estimativa firme:** pelo menos 5, em pelo menos 2 dias de estudo.
6. A tela do conceito mostra "Precisa de" e "É base para", cada um com o seu nível de evidência. Uma lista mostra os **pré-requisitos com dificuldade**: conceitos de que outros dependem e que tiveram "errei" ou "difícil" nos últimos 30 dias. São contagens, não domínio, e a tela não os chama de gargalo.

### Aquecimento
7. Ao abrir a revisão do dia, **até 5 cards** dos pré-requisitos diretos dos conceitos da fila, antes dela. Primeiro os que tiveram "errei" ou "difícil" na última resposta, depois os respondidos há mais tempo. Só cards ativos e já respondidos; nunca do Arquivo (ADR 0045). O foco não os filtra (ADR 0059).
8. A resposta vale como qualquer revisão. O aquecimento pode ser pulado.
9. **Trava leve:** se um pré-requisito está "não testado" ou teve "errei" na última resposta, a revisão avisa, com o nome. Nunca bloqueia.

Os números (5, 2, 30 e 5) são o ponto de partida e o Rafael os muda.

## O que fica para depois
| Parte | Entra quando |
|---|---|
| BKT, Elo e gargalo por domínio | houver meses de revisões |
| Estados automáticos e zoom | houver estimativa de domínio para decidir a troca |
| Orçamento e metas por importância | a fila do dia passar do que ele quer fazer |
| Sondagem | houver conceito não testado com card que ele queira medir |
| Projeção no Neo4j e desenho do mapa | houver ligações que valham a pena olhar |
| Área e eixo como estrutura (ADR 0035) | a área em texto atrapalhar |

## Entregas, nesta ordem
1. Pré-requisitos: domínio, API, tela do conceito e as duas ferramentas do MCP.
2. Nível de evidência e a lista de pré-requisitos com dificuldade.
3. Aquecimento e trava leve.

## Consequências
- Migração no esquema `conhecimento`; a Prática e a Avaliação leem os pré-requisitos por um contrato publicado.
- O glossário ganha aquecimento, trava leve e pré-requisito antes do código.
- Com poucas ligações, o aquecimento quase não aparece. O efeito cresce com o uso.
- O conector precisa ser atualizado para enxergar as ferramentas novas.

## Alternativas descartadas
- A F3b inteira de uma vez: BKT, estados e zoom decidiriam com dados que ainda não existem.
- Começar pelo Neo4j: ensina a ferramenta, mas não muda o estudo.
- O assistente ligar só com aprovação: mais uma fila para ele esvaziar.
