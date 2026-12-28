# 0065 — O Sabiá sai do notebook e vai para o Google Cloud Run

- **Status:** Aceita (2026-12-27) · **Data:** 2026-12-27 · **Origem:** pedido do Rafael em 2026-12-27, depois de a internet de casa cair e levar o app junto; substitui a hospedagem da ADR 0016 (opção A) e, na ADR 0041, onde o servidor roda, como se atualiza e o aviso de queda; muda quem chama o servidor nas ADRs 0028, 0046 e 0055

## Contexto
O banco (Neon), as cópias (R2) e o login (Cloudflare Access) já estão na nuvem. O programa ainda roda no notebook: sem internet ou energia em casa, o app e o conector do assistente saem do ar.

O Rafael não quer pagar por mês (a ADR 0016 já pedia custo zero) nem depender do computador. Quer também aprender a usar o serviço. O Cloudflare hospeda de graça os outros projetos dele, que são Workers em JavaScript. O Sabiá é Python com Postgres e lá precisaria do Containers, que só existe no plano pago.

O Cloud Run roda um contêiner, desliga quando ninguém usa e tem uma cota gratuita por mês: 2 milhões de pedidos, 180 mil segundos de processador e 360 mil GiB-segundos de memória, na cobrança por pedido (consultado em 2026-12-27).

## Decisão

### Onde roda
1. **O servidor inteiro (PWA, API e MCP) roda num contêiner no Cloud Run, em São Paulo**, a mesma cidade do banco. Continua um processo só, sem regra nova: domínio e aplicação não mudam.
2. **Zero instância parada, no máximo uma ligada**, com cobrança por pedido, 1 processador e 512 MiB.
3. **Neon, R2, Access e os endereços públicos continuam os mesmos.** O iPhone e os assistentes não precisam ser reconfigurados.

### Como se entra
4. **Um Worker gratuito do Cloudflare fica na frente**, nos endereços de hoje, e só repassa o pedido. Ele é necessário porque o Cloud Run não liga endereço próprio direto em São Paulo. No endereço do MCP, só repassa `/mcp`.
5. **O Cloud Run não fica aberto:** só aceita quem tem a credencial do Worker, uma conta de serviço que só pode chamar este serviço. Ela vai em `X-Serverless-Authorization`, sem ocupar o cabeçalho de login.
6. **O servidor continua conferindo o comprovante do Access** (ADR 0028), porta por porta, com falha fechada. O Worker não decide quem entra.
7. **Na nuvem não existe pedido local.** A entrada sem login de `127.0.0.1` fica desligada por configuração e vale só no desenvolvimento.
8. **Uma terceira porta, para as rotinas**, com aplicação própria no Access e credencial de máquina. Ela só abre as rotas da conferência e do lembrete. Não abre aprovação, PWA nem MCP.

### O que hoje são tarefas do Windows
9. **Lembrete:** o Cloud Scheduler chama o servidor de hora em hora, pela porta das rotinas. Quem decide se avisa continua sendo o servidor.
10. **Cópia diária:** uma tarefa do Cloud Run, com a mesma imagem e o `pg_dump` 18, uma vez por dia. As regras de guardar e apagar não mudam.
11. **Conferência pelo Opus: fica no notebook**, porque usa o plano do Claude do Rafael (ADR 0046). Passa a chamar o endereço público pela porta das rotinas. Com o notebook desligado, os cards que dependem dela esperam; revisar funciona.
12. **Aviso de queda:** o sinal ao healthchecks.io passa a sair no fim de cada rodada do lembrete, que atravessa o endereço, o login, o servidor e o banco. Uma queda é avisada em até cerca de 1h30, e não mais em 15 minutos.

### Senhas e publicação
13. **Senhas no Secret Manager**, separadas: o servidor não lê a chave do R2, e a cópia não lê a do lembrete. Nada de senha, nome do projeto ou endereço interno do Google no repositório, que é público.
14. **Publicar continua um ato deliberado:** um fluxo do GitHub, disparado à mão, só a partir da `main` com CI verde. Ele monta a imagem, faz a cópia do banco, aplica as migrações e só então troca a versão. O acesso ao Google é por identidade temporária, sem chave guardada. Voltar é apontar para a versão anterior.
15. **Aceitar esta ADR autoriza criar esse arquivo em `.github/workflows/`.** O CI que já existe não muda.

### Para continuar de graça
16. **Três travas:** no máximo uma instância; aviso por e-mail quando houver qualquer gasto; e corte automático, que desliga o faturamento do projeto do Google ao chegar a US$ 1. O corte tira o Sabiá do ar, mas não toca nos dados, que não ficam no Google.
17. **O projeto do Google é só do Sabiá**, para o corte não atingir outra coisa.

## Entregas, nesta ordem
1. **Preparar, sem mexer no que está no ar:** imagem, modo nuvem, porta das rotinas e testes.
2. **Testar:** o Rafael cria a conta e o projeto, com um guia passo a passo que explica cada peça. Subo o Sabiá num endereço de teste, com um banco separado e dados inventados.
3. **Virar:** os endereços passam do túnel para o Worker. O lembrete e a cópia trocam de lugar no mesmo passo, para não rodarem em dobro.
4. **Aposentar o notebook:** depois de duas semanas sem problema, os serviços e tarefas do Windows saem, menos a conferência. Até lá, voltar é devolver os endereços ao túnel.

**Só passa da 2 para a 3 se**, no iPhone do Rafael:
- responder um card com o servidor acordado não parecer mais lento do que hoje;
- a primeira abertura depois de um tempo parado levar até 10 segundos;
- o uso medido, projetado para o mês, ficar abaixo de um terço da cota;
- o ChatGPT e o Claude usarem o conector sem prender uma conexão aberta, que gastaria a cota.

Se algum falhar, o Sabiá fica no notebook e esta ADR volta para a conversa.

## Fora desta decisão
- **Login próprio e mais de um usuário** (ADR 0001).
- **Reescrever em JavaScript** ou trocar de banco.
- **O Neo4j** (ADR 0006): projeção, decidido quando ela for ligada.

## Consequências
- Queda de internet, energia ou reinício do notebook não derruba mais o Sabiá.
- A primeira abertura do dia espera o servidor e o banco acordarem.
- **O Google exige conta de faturamento, em geral com cartão.** O gratuito é uma cota, não uma garantia: o Google pode mudá-la, e São Paulo tem preço mais alto, então ela rende menos do que os números acima.
- **O corte de gasto pode atrasar algumas horas**, porque o Google demora a informar o consumo. O pior caso, uma instância ocupada o mês inteiro sem corte, ficaria na ordem de US$ 60 a 100. O item 5 existe também para um estranho não conseguir provocar isso.
- A credencial do Worker (item 5) é uma chave duradoura: fica só no cofre do Worker, com o mínimo de poder, e a troca dela entra no manual de operação.
- São mais peças para entender (Cloud Run, Secret Manager, Scheduler, Worker), e o Google passa a processar o conteúdo dos cards. O que não se guarda continua não se guardando (ADR 0016).
- O contêiner deixa pronta a saída: serve em qualquer hospedagem, inclusive na VPS da opção C.

## Alternativas descartadas
- **Cloudflare Containers:** o mais simples de ligar aos endereços, mas a partir de US$ 5 por mês.
- **Continuar no notebook com internet reserva (4G):** custa por mês e ainda depende do computador ligado.
- **Máquina gratuita do Google (e2-micro):** só nos Estados Unidos, longe do banco, e com um sistema inteiro para manter atualizado.
- **Cloud Run nos Estados Unidos:** aceita endereço próprio e a cota rende mais, mas cada consulta ao banco atravessaria o continente.
- **Cloud Run aberto, só com o login do Access:** seguro para os dados, mas qualquer um que achasse o endereço ligaria o servidor e gastaria a cota.
- **Balanceador de carga do Google para o endereço próprio:** cobra por mês, mesmo sem uso.
