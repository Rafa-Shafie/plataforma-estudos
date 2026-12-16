# 0054 — Caderno de erros

- **Status:** Proposta · **Data:** 2026-12-16 · **Origem:** briefing (F2); adendo v1.2; ADR 0016, 0036 e 0038; desenho aprovado pelo Rafael em 2026-12-16

## Contexto
Lista, simulado e prova dizem o que o Rafael erra e por quê, e isso se perde. A F2 só fecha com uma lista e um simulado registrados por conceito e o primeiro padrão de erro à vista.

## Decisão
1. **A tentativa mora em Prática** (tabela `pratica.tentativa`): uma por questão, com a fonte (fixação, lista, simulado ou prova), o nome da atividade, o número da questão, o dia em que foi feita, **um** conceito, acerto ou erro, o tipo do erro e a confiança (os dois últimos opcionais). **Nunca o enunciado, as alternativas ou a resposta** (ADR 0016 e 0036).
2. **Tipos de erro:** lacuna (não sabia), confusão (trocou por outro conceito), aplicação (sabia a teoria e errou ao usar), interpretação (entendeu errado a pergunta) e descuido (pressa ou atenção).
3. **Nasce proposta e só conta depois que o Rafael confirma** na aba Aprovar (ADR 0038), onde ele pode corrigir o conceito, o acerto e o tipo. A aprovação automática de cards não vale aqui. Confirmar exige conceito aprovado.
4. **A mesma questão** (fonte, nome da atividade, número e dia) não se repete. Refazer a lista outro dia é outra tentativa. O servidor recusa dado pessoal, como nas dúvidas (ADR 0053).
5. **Descartar, não apagar**, com volta. Vale também para uma já confirmada: ela deixa de contar, e restaurada volta a esperar confirmação.
6. **A Avaliação conta pelos eventos** `pratica.tentativa_confirmada.v1` e `pratica.tentativa_anulada.v1`, com modelo de leitura próprio.
7. **Padrão de erro:** o mesmo tipo de erro em **3 conceitos diferentes** nas atividades dos **últimos 90 dias**. Calculado por código (ADR 0008).
8. **Onde aparece:** aba Progresso, na parte "Erros", separada do acerto dos cards. Não mexe em agenda, nota nem aproveitamento.
9. **No MCP:** `registrar_tentativa` (lista, simulado, fixação e prova na mesma ferramenta) e `consultar_tentativas`. Confirmar, corrigir e descartar são só na PWA.

## Consequências
- Migração 0013 (duas tabelas novas; nada existente muda).
- Peso por fonte, dificuldade e efeito no domínio ficam para a F3, com os dados já guardados.
- Os conectores precisam ser atualizados para as duas ferramentas aparecerem.

## Alternativas descartadas
- Uma ferramenta por fonte (`registrar_simulado` à parte, como no adendo): seriam os mesmos campos.
- Guardar o enunciado para reconhecer a repetição: proibido (ADR 0016).
- Contar o que o assistente registrou sem confirmação: um erro dele viraria dado do Rafael.
