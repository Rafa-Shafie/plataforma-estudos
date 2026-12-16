# 0055 — Lembrete de revisão no iPhone

- **Status:** Proposta · **Data:** 2026-12-16 · **Origem:** F1 só fecha com uma semana revisando todo dia; o Rafael aprovou o plano e a hora (20h) em 2026-12-16

## Contexto
A revisão diária é o que falta para fechar a F1, e nada lembra o Rafael de abrir o app. A PWA na tela de início do iPhone (iOS 16.4 ou mais novo) recebe avisos pelo Web Push, sem loja nem serviço pago.

## Decisão
1. **Um aviso por dia, na hora cheia escolhida por ele** (padrão 20h, no fuso dele), **só se houver card para revisar** pela mesma conta da tela de revisão (vencidos mais os novos que faltam para a meta).
2. **O texto é só a quantidade** ("8 cards para revisar"). Nunca o conteúdo de um card (ADR 0016).
3. **Uma olhada por dia.** Se não há card na hora, não avisa depois. Se o notebook estava desligado, a primeira rodada depois de ligar ainda vale, até a meia-noite. Se nenhum aparelho recebeu, tenta de novo na hora seguinte.
4. **Liga-se na própria PWA**, aparelho por aparelho (no máximo 5), com um botão de teste. **Não há ferramenta MCP:** o assistente não liga, não desliga nem manda aviso.
5. **Quem decide é o servidor.** A tarefa agendada "Estudos - lembrete de revisao" chama a API local de hora em hora; regra em `pratica`, envio atrás de porta.
6. **Web Push direto, sem intermediário nosso:** cifra da RFC 8291 e identificação VAPID (RFC 8292), com `cryptography` e `pyjwt`, que o projeto já usa. O teste compara com o exemplo da norma.
7. **A chave do servidor** fica em `ESTUDOS_LEMBRETE_CHAVE`, no arquivo de configuração, como as outras senhas. O contato que a norma pede é o endereço da própria PWA, sem e-mail.
8. **O servidor só chama os serviços de aviso conhecidos** (Apple, Google, Mozilla e Microsoft): o endereço vem do aparelho e não pode apontar para qualquer lugar.

## Consequências
- O aviso passa pelo serviço da Apple, cifrado: ela vê quando e para quem, não o texto.
- Depende do notebook ligado, com o Windows conectado na conta dele. Tela bloqueada serve.
- Migração 0014 (`pratica.lembrete` e `pratica.inscricao_de_aviso`).
- O banco passa a ser consultado de hora em hora mesmo sem uso, como na conferência (ADR 0046).

## Alternativas descartadas
- Um alarme no app Relógio ou Lembretes do iPhone: não custa nada, mas toca mesmo sem card e não diz quantos.
- `pywebpush`: traz quatro dependências sem tipos, e a cifra são poucas linhas com teste da norma.
- Avisar mais de uma vez por dia: vira ruído, e o ritmo combinado é leve.
