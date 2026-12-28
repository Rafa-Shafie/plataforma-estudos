# 0066 — O Painel lê a contagem de revisões por dia

- **Status:** Aceita (2026-12-28) · **Data:** 2026-12-28 · **Origem:** pedido do Rafael em 2026-12-28; acrescenta uma porta às da ADR 0028 e da ADR 0065 · **Texto revisto** em 2026-12-28, com o ok do Rafael, para tirar endereço real e dado pessoal; a decisão não mudou

## Contexto
O Rafael tem um app próprio, o Painel (um Cloudflare Worker), que precisa saber em quais dias houve revisão, para marcar o dia sozinho. Hoje o Sabiá só conta isso para quem entra na PWA ou usa o conector, e os dois acessos abrem muito mais do que uma contagem.

## Decisão

### O que sai
1. **`GET /api/integracoes/painel/dias?de=AAAA-MM-DD&ate=AAAA-MM-DD`**, só leitura, no endereço da PWA. O `/api` segue o padrão do projeto.
2. A resposta:
   ```json
   {"fuso":"America/Sao_Paulo","gerado_em":"2027-01-03T09:00:00-03:00",
    "historico_desde":"2026-12-07","dias":[{"dia":"2027-01-02","revisoes":12}]}
   ```
3. **Só a contagem.** Nada de pergunta, resposta, área, conceito, espaço, nota ou horário.
4. **`dia` é o dia de estudo**, o que vira às 03:00.
5. **Que dias vêm:** os de `de` a `ate` que estejam entre `historico_desde` e hoje, em ordem. Dia sem revisão vem com 0. Antes do histórico e no futuro não vem nada. Sem nenhuma revisão no banco, `historico_desde` é `null` e `dias` é vazio.
6. **Pedido:** `de` e `ate` obrigatórios, no máximo 62 dias contando os dois. Data faltando ou inválida, período invertido ou longo demais: 422.

### O que conta como revisão
7. **Toda resposta a um card que não foi desfeita** (ADR 0032): de todos os espaços, do aquecimento, de card novo e repetida no mesmo dia.
8. **Não conta:** resposta desfeita, "Está errado" (não tem nota), aprovação de card, resultado de prova e dúvida.

### Quem entra
9. **Aplicação própria no Access, só para este caminho**, com uma única política *Service Auth* que aceita o *service token* do Painel. Não há endereço novo nem mudança no túnel.
10. **O servidor confere o JWT com o AUD dessa aplicação** (`ESTUDOS_ACCESS_PAINEL_AUD`). Esse AUD só vale para `GET` nesse caminho: não abre a PWA, o resto da API, o MCP nem as rotinas. O login da PWA e o do conector também não abrem este caminho.
11. **Falha fechada:** sem a variável, o caminho recusa todo pedido de fora; com o AUD igual ao de outra porta, o servidor não sobe. Pedido local (`127.0.0.1`) segue sem login, como na ADR 0023.
12. **O segredo do token fica só no cofre do Worker do Painel.** O Sabiá não o conhece, e ele não passa por repositório, log nem conversa.

### No código
13. Um caso de uso na Prática, que já é dona das revisões, e uma rota REST que só traduz. Sem tabela, migração, porta nova ou ferramenta MCP.

## Consequências
- **A contagem de um dia pode diminuir** quando uma resposta é desfeita. O Painel deve reler os últimos dias, e não gravar o dia de uma vez por todas.
- **Sem resposta não é zero.** Com o Sabiá fora do ar ou o token vencido, o Painel recebe erro e deve deixar o dia como está.
- **O Painel precisa da opção `global_fetch_strictly_public`.** Ele está na mesma zona do Sabiá, e sem ela o pedido vai direto à origem, sem passar pelo Access; o servidor recusaria.
- **O token tem prazo.** O padrão do Cloudflare é um ano: escolha na criação um prazo maior, ou sem validade.
- Na nuvem (ADR 0065), o Worker da frente repassa este caminho como os outros, e a variável nova entra na configuração do servidor.

## Alternativas descartadas
- **Endereço próprio para o Painel:** separa mais, mas pede DNS, mudança no túnel e, depois, outra rota no Worker da frente.
- **Dar ao Painel o token das rotinas:** abriria o envio do lembrete e a conferência.
- **Pôr o token do Painel na aplicação da PWA:** abriria a aprovação e todos os cards.
- **Uma chave própria do Sabiá, sem o Access:** um segundo tipo de login para manter.
- **O Sabiá avisar o Painel a cada revisão:** exigiria guardar um segredo do Painel e tratar falha de entrega.
