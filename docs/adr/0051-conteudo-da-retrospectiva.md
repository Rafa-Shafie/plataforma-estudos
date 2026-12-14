# 0051 — O que a retrospectiva do ano mostra

- **Status:** Proposta · **Data:** 2026-12-14 · **Origem:** pedido do Rafael em 2026-12-12; detalha o ponto 6 da ADR 0049

## Contexto
A ADR 0049 diz que a retrospectiva aparece de 15 de dezembro a 15 de janeiro, sobre o ano que termina, e não diz o que ela mostra. As contas do Progresso já existem; falta decidir o que o ano ganha de próprio.

## Decisão
1. **Mora dentro da aba Progresso**, em `#/progresso/retrospectiva`. Enquanto está aberta, o Progresso mostra um aviso no topo. Fora da época a tela continua acessível pelo endereço e avisa que mostra o ano até agora.
2. **Qual ano:** de 15 a 31 de dezembro, o corrente; de 1 a 15 de janeiro, o anterior.
3. **Conteúdo**, todo calculado por código em Avaliação, com as regras da ADR 0049 (primeira resposta do dia, faixas, mínimo de 5 respostas):
   - respostas, cards diferentes, cards novos e **dias com revisão** (quantos dias, de que dia a que dia; nunca tempo estudado, ADR 0009);
   - respostas e cards **mês a mês**;
   - o acerto do ano e as notas dadas;
   - **onde foi melhor** (até 3 áreas em "bem") e **onde pede atenção** (até 3 áreas em "mal" ou "mais ou menos"); área com menos de 5 respostas fica de fora;
   - a confiança no ano (acerto em cada grau, sem a faixa) e quantas vezes ele achava que sabia e errou, e achava que não e acertou.
4. **Sem comparação com outros anos nem sequência de dias seguidos**: o primeiro seria vazio e o segundo vira cobrança. Se ele quiser, entra depois.

## Consequências
- Sem migração: usa o modelo de leitura do Progresso.
- Um ano sem respostas diz isso em vez de mostrar zeros.

## Alternativas descartadas
- Uma tela fora da aba Progresso: mais um lugar para achar, e o conteúdo é o mesmo.
- Texto pronto gerado por LLM: o que é métrica é código (ADR 0008).
