# Guia: criar a conta e o projeto do Sabiá no Google Cloud

Para o Rafael. É a parte da etapa 2 da [ADR 0065](adr/0065-sabia-no-cloud-run.md) que só ele pode fazer: criar a conta, pôr o cartão e criar o projeto. O Sabiá do dia a dia continua como está e nada aqui mexe nele.

Regras do Google consultadas em 2026-12-28. As telas mudam: os nomes dos botões estão em português, com o inglês da documentação entre parênteses, e o texto pode variar um pouco.

## Antes de começar
- **Faça pelo navegador**, com calma. Uma tela grande ajuda, e nada é instalado. São quatro passos.
- **Escolha a conta Google** que vai ser a dona do Sabiá. Use uma que você não pretende abandonar.
- **Ligue a verificação em duas etapas** nessa conta, em [myaccount.google.com/security](https://myaccount.google.com/security). O Google Cloud exige.
- **Tenha um cartão de crédito físico.** Pré-pago não é aceito, e virtual pode ser recusado.
- **Senha, número de cartão e código de verificação nunca vão para o chat nem para o repositório.**

## As peças, em uma frase cada
| Peça | Para que serve no Sabiá |
|---|---|
| **Google Cloud** | Os computadores do Google, alugados por uso. |
| **Conta de faturamento** | Quem paga, se houver o que pagar. É onde fica o cartão. |
| **Projeto** | A pasta que guarda tudo do Sabiá, separada do resto. |
| **Orçamento** | O vigia do gasto: manda e-mail quando passa de um valor. |
| **Cloud Run** | Liga o Sabiá quando alguém abre e desliga depois. |
| **Artifact Registry** | A prateleira onde fica o pacote do Sabiá, pronto para o Cloud Run. |
| **Secret Manager** | O cofre das senhas. |
| **Cloud Scheduler** | O despertador: dispara o lembrete e a cópia diária. |

Você só mexe nas quatro primeiras. As outras eu configuro depois, explicando.

## Por que não há cobrança nesta fase
Conta nova ganha um **teste grátis de 90 dias**, com US$ 300 de crédito. Enquanto ele durar, o Google não cobra o cartão, mesmo que algo gaste demais: o crédito paga e, se acabar, tudo para.

A cobrança só passa a ser possível se você clicar em **Ativar** (*Activate*), que transforma a conta em paga.

> **Não clique em "Ativar" agora**, mesmo que o Google insista com faixas e e-mails.

Sem ativar, tudo é desligado ao fim dos 90 dias. Por isso você só ativa se o teste for aprovado, antes de o Sabiá de verdade mudar para lá, e com o corte automático já funcionando.

## Passo 1: criar a conta
1. Abra [console.cloud.google.com/freetrial](https://console.cloud.google.com/freetrial) e entre com a conta escolhida.
2. Em país, escolha **Brasil**. A moeda fica em reais e não dá para trocar depois.
3. Se perguntar o tipo de conta, escolha **individual** (pessoa física).
4. Preencha nome, endereço e cartão. Pode pedir CPF.
5. Conclua. Pode aparecer no cartão uma reserva de até US$ 1. É só verificação, não é cobrança, e some em alguns dias (pode levar até um mês).

**Deu certo se** o painel abrir e mostrar o crédito e os dias restantes do teste.

**Pare e me avise se** a tela não oferecer o teste grátis. Isso acontece com quem já pagou por Google Cloud, Maps ou Firebase, e aí a proteção acima não vale.

## Passo 2: criar o projeto do Sabiá
O Google cria sozinho um "My First Project". Ignore-o: o Sabiá precisa de um só dele, para o corte de gasto não atingir outra coisa.

1. Abra [console.cloud.google.com/projectcreate](https://console.cloud.google.com/projectcreate).
2. Em **Nome do projeto** (*Project name*), escreva `Sabia`, sem acento.
3. Logo abaixo aparece o **ID do projeto** (*Project ID*). Aceite o sugerido. Ele é permanente e aparece em endereços, então não ponha seu nome nem e-mail.
4. Se perguntar a conta de faturamento, escolha a que você acabou de criar. Em organização, deixe **Sem organização** (*No organization*).
5. Clique em **Criar** (*Create*).

**Deu certo se** `Sabia` aparecer no seletor de projetos, no alto da tela. Deixe-o selecionado.

## Passo 3: ligar o aviso de gasto
1. Abra [console.cloud.google.com/billing](https://console.cloud.google.com/billing), entre na sua conta de faturamento e, em **Gerenciamento de custos** (*Cost management*), clique em **Orçamentos e alertas** (*Budgets & alerts*).
2. Clique em **Criar orçamento** (*Create budget*).
3. Escolha **somente alertas** (*Alerts only*). O outro tipo, que pausa o serviço, parece contar também o uso gratuito e poderia parar o Sabiá sem você ter gastado nada.
4. Nome: `Sabia`.
5. Escopo: período **mensal** e, em projetos, **só** o `Sabia`.
6. Em **Economias** (*Savings*), desmarque só **Promoções** (*Promotions*). Assim o crédito de US$ 300 não esconde um gasto. Deixe o resto marcado, para o uso gratuito não contar como gasto.
7. Valor: **especificado** (*Specified amount*), **R$ 5**, perto de US$ 1.
8. Nos limites de alerta, use **1%**, **50%** e **100%** do gasto real (*Actual*). O de 1% avisa a partir de R$ 0,05.
9. Deixe marcado o e-mail para os administradores de faturamento, que é você, e clique em **Concluir** (*Finish*).

Se alguma opção não existir ou não aceitar o valor, deixe como o Google sugerir e me conte. Eu acerto depois.

**Isto só avisa, não corta.** O corte automático é outra peça. Eu instalo e testo antes de subir o Sabiá.

## Passo 4: abrir o Cloud Shell e me chamar
O Cloud Shell é um terminal do Google, dentro do navegador, já com o programa de comandos (`gcloud`) instalado e conectado à sua conta. Nada precisa ser instalado no seu computador.

1. Abra [shell.cloud.google.com](https://shell.cloud.google.com) com a mesma conta e, se pedir, clique em *Authorize*.
2. Escreva no chat: **"conta e projeto criados"**, e o que saiu diferente do guia. Não precisa mandar o ID do projeto.

Daí em diante os comandos rodam **no seu Cloud Shell**, com você colando um de cada vez, pelo [passo a passo da nuvem](nuvem.md). Eu não alcanço a sua conta: se algo der errado, cole no chat a mensagem de erro, sem senha nem identificador.

## O que fazemos depois
1. Corte automático de gasto, testado.
2. Cofre de senhas, prateleira da imagem e publicação pelo GitHub.
3. Banco separado, com cards inventados, e um endereço de teste protegido pelo seu login.
4. Medições. Você testa no iPhone, e os critérios da ADR 0065 dizem se o Sabiá muda.

## Lista rápida
- [ ] Verificação em duas etapas ligada
- [ ] Conta criada, com o teste grátis aparecendo
- [ ] Projeto `Sabia` criado
- [ ] Orçamento de R$ 5 com e-mail
- [ ] **Não** cliquei em "Ativar"
- [ ] Avisei no chat

## Fontes
- [Cloud Shell](https://docs.cloud.google.com/shell/docs/features)
- [Teste grátis e cotas gratuitas](https://docs.cloud.google.com/free/docs/free-cloud-features)
- [Formas de pagamento](https://docs.cloud.google.com/billing/docs/how-to/payment-methods)
- [Verificação em duas etapas](https://docs.cloud.google.com/docs/authentication/mfa-requirement)
- [Criar projetos](https://docs.cloud.google.com/resource-manager/docs/creating-managing-projects)
- [Orçamentos e alertas](https://docs.cloud.google.com/billing/docs/how-to/budgets)
- [Orçamento que pausa o serviço](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps)
