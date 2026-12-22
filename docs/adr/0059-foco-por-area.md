# 0059 — Foco: as áreas do momento vêm primeiro

- **Status:** Aceita (2026-12-22) · **Data:** 2026-12-22 · **Origem:** conversa com o Rafael em 2026-12-22 (dar prioridade ao trabalho e, depois, à faculdade); muda a ordem dos cards novos da ADR 0048

## Contexto
Os cards novos entram na revisão do mais antigo para o mais recente. A prioridade da fila de aprendizado (ADR 0047) não vale ali. A prioridade calculada só está prevista para a F5, e o Rafael volta ao trabalho em 18/01/2027 com pouco tempo por dia. Card do que ele não está estudando o desanima (ADR 0045).

## Decisão
1. **Foco é um conjunto de áreas** que o Rafael marca e desmarca na aba Conceitos. Só ele muda, pela PWA; o MCP não.
2. **Com foco, a meta do dia só usa cards novos das áreas em foco**, do mais antigo para o mais recente. Se acabarem, a sessão fica menor: não completa com outras áreas.
3. **Os cards novos de fora do foco esperam.** Aparecem em "Continuar com cards novos", depois dos do foco.
4. **Os vencidos não mudam:** aparecem todos, de qualquer área. O foco escolhe o que começar, não o que esquecer.
5. **Sem foco marcado, tudo fica como hoje.**
6. O lembrete e as consultas do MCP contam os novos pela mesma regra da sessão.
7. A área é o texto de hoje (ADR 0035). Na F3 o foco passa a apontar para a estrutura nova, e poderá ser uma disciplina.

## Consequências
- O foco mora em Prática, com uma tabela pequena e uma migração.
- Uma área com o nome escrito de outro jeito fica fora do foco até ser corrigida.
- Quando a prioridade calculada chegar (F5), esta decisão é revista.

## Alternativas descartadas
- Usar a prioridade da fila de aprendizado: quase tudo nela é "alta", e ela trata do que falta estudar, não do que se revisa.
- Arquivar o que está fora do foco: tira também os vencidos, e os já respondidos recomeçam como novos na volta.
- Completar a meta com outras áreas: traria de volta o card que desanima.
