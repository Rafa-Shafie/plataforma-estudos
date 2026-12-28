# Passo a passo: o Sabiá no Cloud Run

Etapas 2 e 3 da [ADR 0065](adr/0065-sabia-no-cloud-run.md). Antes disto vem o [guia da conta e do projeto](guia-google-cloud.md). Nada aqui roda sozinho.

**Regras que valem o tempo todo**
- Senha, chave e identificador do Google não vão para o chat nem para o repositório.
- Arquivo com senha é criado no computador, enviado ao cofre e apagado.
- Até a virada, o notebook continua sendo o Sabiá de verdade.

## As peças
| Arquivo | O que faz |
|---|---|
| `nuvem/worker/` | o Worker na frente do Cloud Run |
| `nuvem/montar.sh` | cria contas, cofre, prateleira, corte de gasto e agendas |
| `nuvem/corte/` | a função que desliga o faturamento |
| `nuvem/limpeza.json` | guarda só as imagens recentes (o gratuito é 0,5 GB) |
| `.github/workflows/publicar.yml` | publica, à mão, a partir da `main` |

## Etapa 2: ambiente de teste

Banco separado, cards inventados, endereços de teste. Nada do que é de verdade é tocado.

### 1. Montar
No computador com `gcloud` conectado (no Windows, pelo Git Bash):

```
PROJETO=<id do projeto> bash nuvem/montar.sh base
```

Ele imprime três valores. **Você** os põe em *GitHub > Settings > Secrets and variables > Actions*, como *secrets* (nunca como *variables*, que aparecem nos registros).

### 2. Corte de gasto, antes de subir qualquer coisa
```
PROJETO=<id> CONTA_DE_FATURAMENTO=<id> bash nuvem/montar.sh corte
```
1. No orçamento `Sabia`, em *Gerenciar notificações*, ligue o tópico `sabia-gasto`.
2. Ensaio (não desliga nada): `gcloud pubsub topics publish sabia-gasto --project=<id> --message='{"costAmount":9,"budgetAmount":5}'`. No registro da função deve aparecer `cortaria`.
3. Para valer: `CORTE_SIMULADO=nao PROJETO=<id> CONTA_DE_FATURAMENTO=<id> bash nuvem/montar.sh corte`.
4. **Teste de verdade, uma vez:** publique a mesma mensagem, veja o projeto ficar sem faturamento e ligue-o de novo em *Faturamento > Meus projetos*. Se não desligar, pare aqui.

### 3. Banco e endereços de teste
Você cria:
- no Neon, um banco (ou *branch*) **vazio** para o teste;
- na Cloudflare, dois endereços de teste, cada um com aplicação própria no Access (um como o app, outro como o conector).

### 4. A senha do servidor
Um arquivo `servidor.env`, uma linha `NOME=valor`, com o **banco de teste** em `ESTUDOS_BANCO_URL` e as variáveis do Access (as do README) com os endereços e AUDs de teste. **Deixe de fora** `ESTUDOS_AVISO_SERVIDOR_URL` (o teste esconderia uma queda do notebook) e a chave do lembrete de verdade.

```
gcloud secrets versions add sabia-servidor --project=<id> --data-file=servidor.env
```
Apague o arquivo. O gratuito são 6 versões ativas: depois de trocar, destrua a anterior (`gcloud secrets versions destroy <n> --secret=sabia-servidor`).

### 5. Primeira publicação
Em *GitHub > Actions > Publicar na nuvem > Run workflow*, **desmarque "Fazer a cópia do banco"**. A cópia só existe depois da virada: antes disso, um banco de teste poderia gravar no lugar das cópias verdadeiras.

### 6. O Worker
```
PROJETO=<id> bash nuvem/montar.sh porta
```
Depois, em `nuvem/worker/` (precisa do Node; `npx wrangler login` na primeira vez):

```
npx wrangler deploy
npx wrangler secret put ORIGEM              # o endereço impresso acima
npx wrangler secret put ENDERECO_DO_MCP     # só o nome, sem https://
npx wrangler secret put CONTA_DE_SERVICO    # cole o conteúdo de porta.json
```
Crie `porta.json` com o comando impresso, use e **apague**. No painel da Cloudflare, ligue as rotas `<endereço de teste>/*` ao Worker `sabia-porta`, com falha **fechada** (*fail closed*).

### 7. Medir
Só se passa adiante se, no iPhone:
- [ ] responder um card com o servidor acordado não parecer mais lento;
- [ ] a primeira abertura depois de parado levar até 10 segundos;
- [ ] o uso projetado para o mês ficar abaixo de um terço da cota;
- [ ] ChatGPT e Claude usarem o conector sem deixar conexão aberta.

## Etapa 3: virar

Num dia em que dê para testar em seguida.

1. Troque o `sabia-servidor` pela configuração de verdade (banco, Access, lembrete, aviso, porta das rotinas), a partir do `ambiente.env` do notebook.
2. Crie o segredo da cópia, com `ESTUDOS_BANCO_URL`, as quatro `ESTUDOS_R2_*` e `ESTUDOS_AVISO_COPIA_URL` num arquivo `copia.env`:
   ```
   gcloud secrets create sabia-copia --project=<id> --replication-policy=user-managed --locations=southamerica-east1 --data-file=copia.env
   gcloud secrets add-iam-policy-binding sabia-copia --project=<id> --member=serviceAccount:sabia-copia@<id>.iam.gserviceaccount.com --role=roles/secretmanager.secretAccessor
   ```
3. No notebook, pare o que passaria a rodar em dobro: o serviço `estudos-api` e as tarefas da cópia, do lembrete e do sinal de vida.
4. Publique (agora **com** a cópia marcada).
5. Troque o segredo `ENDERECO_DO_MCP` do Worker e ligue as rotas nos endereços de verdade (app, conector e rotinas).
6. Crie as agendas:
   ```
   PROJETO=<id> ROTINAS_URL=https://<rotinas> ARQUIVO_DAS_CREDENCIAIS=rotinas.env bash nuvem/montar.sh rotinas
   ```
   `rotinas.env` tem as linhas `ID=...` e `SEGREDO=...` da credencial de máquina. Apague depois. Elas ficam guardadas na agenda do Google, visíveis a quem tem acesso ao projeto.
7. No healthchecks.io, o check do servidor passa a período de 1 hora, tolerância de 30 minutos.
8. No notebook, ponha `ESTUDOS_ROTINAS_URL`, `ESTUDOS_ROTINAS_ID` e `ESTUDOS_ROTINAS_SEGREDO` no `ambiente.env`: a conferência passa a falar com a nuvem.

## Voltar atrás
- **Uma versão ruim:** `gcloud run services update-traffic sabia --to-revisions=<revisão anterior>=100 --region=southamerica-east1`. A migração do banco não é desfeita.
- **A mudança inteira:** tire as rotas do Worker (os endereços voltam a cair no túnel), pause as duas agendas (`gcloud scheduler jobs pause`), rode `scripts/atualizar.py` no notebook (para acompanhar as migrações) e religue o serviço e as tarefas.

## Etapa 4
Depois de duas semanas sem problema, saem os serviços e tarefas do Windows, menos a conferência.
