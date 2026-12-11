# 0046 — Conferência: um segundo modelo olha o card antes de ele entrar

- **Status:** Aceita (2026-12-11) · **Data:** 2026-12-11 · **Origem:** pedido do Rafael em 2026-12-11, com o plano aprovado na conversa; muda, só com a conferência ligada, a ADR 0027 e a ADR 0042

## Contexto
Com a aprovação automática (ADR 0042), o card entra sem ninguém ter olhado se o verso está certo: a política confere forma, repetição e procedência, não conteúdo. O Rafael quer que o card escrito por um modelo (o do ChatGPT) seja conferido por outro (o Claude Opus) antes de entrar.

## Decisão
1. **Um segundo interruptor na PWA, desligado de fábrica**, dentro da aprovação automática. Ligado, o card que **entraria sozinho** fica esperando a conferência. O que a política já segurava (duvidoso, parecido) continua esperando o Rafael.
2. **Três pareceres:** *aprovar* (entra), *corrigir* (guarda a versão anterior, muda o texto e entra) e *reter* (fica na aba Aprovar com o motivo). A correção passa de novo pelas conferências da política; se ficar parecida com outro card, o original fica retido.
3. **O conferente não tem ferramenta nenhuma.** É o Claude Code rodando sem tela no notebook, preso ao Opus, que recebe o texto dos cards e devolve só os pareceres, num formato fixo. Quem os aplica é um programa determinístico, pela API local. Nenhuma ferramenta do MCP lista para conferir, aprova ou dá parecer: o ChatGPT não alcança isso.
4. **Sem cobrança por uso:** usa o plano do Claude do Rafael, nunca uma chave de API. Roda de hora em hora e só chama o modelo quando há card esperando.
5. **Rastro:** o card guarda o parecer, o motivo, o modelo que de fato respondeu e o instante. O modelo que **escreveu** é só o que o assistente declara em `modelo`: o Sabiá não tem como comprovar.
6. **O Rafael manda.** Ele aprova, edita ou descarta um card que espera, sem esperar o parecer. O que ele decidiu não muda quando o parecer chega. Desligar a aprovação automática para a conferência; desligar só o segundo interruptor vale para os próximos, e quem já esperava continua esperando.

## Consequências
- Um modelo passa a poder aprovar, só por este caminho e só com os dois interruptores ligados.
- O card não entra na hora: espera a próxima rodada, com o notebook ligado e o usuário conectado.
- A conferência reduz erro, não o elimina: dois modelos podem errar juntos. O botão "está errado" continua.
- O que o Rafael escreveu no despejo vai também para o Claude, que o compara com o card.
- Gasta um pouco do limite do plano do Claude.
- Texto injetado num card pode convencer o conferente a aprová-lo. O estrago é o mesmo de hoje (um card estranho, que se suspende): ele não tem ferramenta para fazer outra coisa.

## Alternativas descartadas
- A plataforma chamar a API da OpenAI ou da Anthropic: custo por uso, chave guardada e LLM dentro do servidor.
- Uma ferramenta do MCP para o Claude aprovar: pela internet, qualquer assistente conectado a alcançaria.
- O ChatGPT revisar o próprio card: não é segunda opinião.
