# 0053 — Diário de dúvidas

- **Status:** Proposta · **Data:** 2026-12-16 · **Origem:** adendo v1.2 (seções 3, 5 e 7); escolha do Rafael em 2026-12-16 como o próximo item da F2

## Contexto
Estudando projeto, curso ou conversando com um assistente, surgem perguntas de entendimento que não viram card (ainda não há resposta) nem item da fila (não é um assunto a estudar). Sem um lugar, elas se perdem. O adendo previa o "diário de dúvidas" e a ferramenta `registrar_duvida`.

## Decisão
1. **A dúvida mora em Prática** (como o mapa de contextos já previa), em tabela própria (`pratica.duvida`). É uma pergunta curta, **aberta** até o Rafael a marcar como **resolvida**. Ao resolver, ele pode escrever o que entendeu (opcional). Pode se ligar a **um** conceito (opcional) e guarda a origem (projeto, curso, livro, artigo, conversa, outro).
2. **Não vira card e não entra em métrica:** não mexe em agenda, nota, Progresso nem domínio. Não publica evento; se um dia contar como evidência, será outra decisão.
3. **O assistente anota e consulta; só o Rafael muda.** No MCP há `registrar_duvida` e `consultar_duvidas`. Resolver, reabrir, descartar e restaurar são só na PWA.
4. **Sem repetição, sem LLM no servidor.** A mesma pergunta (mesmas palavras, sem acento, maiúscula, artigo, preposição ou plural em "s") não é criada de novo. Se estava resolvida, continua resolvida; se estava descartada, o desfecho é `descartada` e nada volta. Perguntas com outras palavras entram como novas.
5. **Descartar, não apagar**, com volta (como na fila, ADR 0050).
6. **Sem dado pessoal.** Recusa e-mail e número longo em qualquer texto, como a fila. Pega só o óbvio.
7. **Na PWA:** dentro da aba **Aprender**, com a chave "Para estudar | Dúvidas" (uma sexta aba não cabe no iPhone).

## Consequências
- Migração 0012 (tabela nova; nada existente muda).
- Os conectores dos assistentes precisam ser atualizados para as duas ferramentas aparecerem.
- A recusa de dado pessoal passa para `compartilhado/texto.py`, usada pelos dois contextos, sem mudar o comportamento da fila.

## Alternativas descartadas
- Usar a fila de aprendizado: a fila é de assunto a estudar, e a dúvida é uma pergunta a responder.
- Deixar o assistente resolver: ele passaria a decidir o que o Rafael entendeu.
- Ligar a vários conceitos: complica a tela sem uso ainda.
