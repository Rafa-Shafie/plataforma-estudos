# 0069 — A conferência sai do notebook

- **Status:** Proposta · **Data:** 2026-12-30 · **Origem:** pedido do Rafael em 2026-12-30: nada deve depender do computador dele. Se aceita, muda o item 3 da ADR 0046 (onde o conferente roda) e, na ADR 0065, o item 11 e a entrega 4

## Contexto
A conferência dos cards pelo segundo modelo (ADR 0046) é a única coisa que a ADR 0065 deixou no notebook, porque usa o plano do Claude, sem cobrança por uso. Com o notebook desligado, os cards que dependem dela esperam.

Três fatos da documentação da Anthropic, consultada em 2026-12-30:
- `claude setup-token` gera um token de um ano, ligado ao plano, para "CI pipelines, scripts, or other environments where interactive browser login isn't available" ([autenticação](https://code.claude.com/docs/en/authentication)).
- `claude -p` com o login do plano continua gastando o limite da assinatura, sem cobrança à parte ([artigo de suporte](https://support.claude.com/en/articles/15036540)).
- Os termos proíbem produto ou serviço que use o plano em nome de outras pessoas, e não tratam diretamente do script pessoal num servidor próprio ([termos](https://code.claude.com/docs/en/legal-and-compliance)).

## Opções

| Opção | Custo | Conferente sem ferramentas | Contra |
|---|---|---|---|
| **A. Tarefa do Cloud Run**, de hora em hora | centavos, se as imagens passarem de 0,5 GB | igual a hoje | imagem própria, com o Claude Code; token de um ano no cofre |
| B. GitHub Actions agendado | zero | igual a hoje | o repositório é público, e os registros também; o token fica no GitHub e roda o que estiver na `main`, sem publicação |
| C. Tarefa agendada do Claude na nuvem | zero | o conferente sim, mas quem o chama é um agente com comandos e com a credencial que aprova cards | função em prévia; a credencial fica no ambiente da sessão |
| D. Desligar a conferência | zero | não há conferente | sem segunda opinião; ou os cards entram sem conferir, ou tudo espera aprovação manual |
| E. Fila que espera | zero | igual a hoje | só anda quando o notebook está ligado |

## Decisão proposta: opção A
1. **Uma tarefa do Cloud Run** roda o mesmo `scripts/conferir.py`, pela porta das rotinas. O conferente continua o Claude Code sem ferramenta nenhuma, preso ao Opus. Nenhuma ferramenta do MCP lista, aprova ou dá parecer.
2. **Imagem separada**, com o Claude Code oficial, sem modificação, numa versão fixa. A imagem do Sabiá não muda.
3. **O token do plano e a credencial das rotinas ficam num segredo só dela**, lido só pela conta dela.
4. **Nunca uma chave de API.** O programa continua apagando as variáveis de chave antes de chamar o modelo.
5. **O Cloud Scheduler dispara** de hora em hora. Sem card esperando, o modelo não é chamado.
6. **Se o token vencer ou o plano recusar, nada é aprovado:** os cards esperam, e a PWA continua permitindo aprovar à mão. A falha precisa gerar aviso.

## O que foi verificado e o que não foi
Verificado: os três fatos acima; o programa do conferente, que só usa a biblioteca padrão e o `claude`; e que `claude -p`, com as opções dele, respondeu dentro de uma sessão na nuvem (o que torna C possível).

Não verificado, e a conferir antes de ligar:
- se `claude setup-token` funciona no Cloud Shell, colando o código no terminal;
- o token dentro de uma tarefa do Cloud Run;
- o tamanho da imagem guardada (o programa tem cerca de 300 MB antes de compactar);
- a leitura dos termos. **É o risco da opção A:** a Anthropic pode entender de outro modo. Nesse caso, volta-se a D ou E.

## Consequências
- A conferência passa a funcionar com o computador desligado.
- O Scheduler fica com três agendas, o limite gratuito por conta de faturamento, e o cofre com três segredos.
- O token precisa ser trocado uma vez por ano.
- Gasta o limite do plano, como hoje.
