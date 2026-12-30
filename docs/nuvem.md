# Passo a passo: o Sabiá no Cloud Run

Etapas 2 e 3 da [ADR 0065](adr/0065-sabia-no-cloud-run.md). Antes disto vem o [guia da conta e do projeto](guia-google-cloud.md). Nada aqui roda sozinho.

**Tudo se faz pelo navegador.** Nada precisa ser instalado num computador: os comandos rodam no [Cloud Shell](https://docs.cloud.google.com/shell/docs/features), um terminal do próprio Google, e o resto é nos painéis do Google, da Cloudflare, do GitHub e do Neon.

**Regras que valem o tempo todo**
- Senha, chave e identificador do Google não vão para o chat nem para o repositório.
- Arquivo com senha só existe em `/tmp` do Cloud Shell, que não é guardado, e é apagado depois de usado.
- Até a virada, o notebook continua sendo o Sabiá de verdade.

## As peças
| Arquivo | O que faz |
|---|---|
| `nuvem/worker/` | o Worker na frente do Cloud Run |
| `nuvem/montar.sh` | cria contas, cofre, prateleira, corte de gasto e agendas |
| `nuvem/corte/` | a função que desliga o faturamento |
| `nuvem/limpeza.json` | guarda só as imagens recentes (o gratuito é 0,5 GB) |
| `.github/workflows/publicar.yml` | publica, à mão, a partir da `main` |

## Guardar as senhas, enquanto o notebook funciona
Faça já. No notebook:

1. Abra o arquivo: `notepad C:\Estudos\config\ambiente.env`.
2. Selecione tudo, copie e cole numa **nota segura do seu gerenciador de senhas**, com o nome `Sabia ambiente.env`.
3. Feche o arquivo sem salvar.
4. Limpe a área de transferência: `Win+V`, *Limpar tudo*. Se nunca usou, copie qualquer outra palavra por cima.

Nada disso passa por chat, e-mail ou repositório.

Se o notebook falhar antes, nada se perde de vez: a senha do banco, o token do R2, os endereços do healthchecks.io e os AUDs do Access se veem ou se refazem nos painéis. A única que só existe ali é `ESTUDOS_LEMBRETE_CHAVE`; sem ela, cria-se outra e cada aparelho liga o lembrete de novo.

## O Cloud Shell
1. Abra [shell.cloud.google.com](https://shell.cloud.google.com) com a conta do projeto e, se pedir, clique em *Authorize*. Já vêm o `gcloud` conectado, o `git` e o Docker.
2. Na primeira vez:
   ```
   git clone https://github.com/Rafa-Shafie/plataforma-estudos
   gcloud config set project <ID do projeto>
   ```
3. Nas outras vezes:
   ```
   cd ~/plataforma-estudos && git pull
   export PROJETO=$(gcloud config get-value project)
   ```

A sessão cai depois de um tempo parada; os arquivos da sua pasta ficam, e as variáveis como `PROJETO` se perdem. O uso gratuito é de 50 horas por semana ([limites](https://docs.cloud.google.com/shell/docs/quotas-limits)).

## Etapa 2: ambiente de teste

Banco separado, cards inventados, endereços de teste. Nada do que é de verdade é tocado.

### 1. Montar
No Cloud Shell, na pasta `plataforma-estudos`:

```
PROJETO=<id do projeto> bash nuvem/montar.sh base
```

Ele imprime três valores. **Você** os põe em *GitHub > Settings > Secrets and variables > Actions*, como *secrets* (nunca como *variables*, que aparecem nos registros).

### 2. Corte de gasto, antes de subir qualquer coisa
```
PROJETO=<id> CONTA_DE_FATURAMENTO=<id> bash nuvem/montar.sh corte
```
O ID da conta de faturamento aparece em `gcloud billing accounts list`.
1. No orçamento `Sabia`, em *Gerenciar notificações*, ligue o tópico `sabia-gasto`.
2. Ensaio (não desliga nada): `gcloud pubsub topics publish sabia-gasto --project=<id> --message='{"costAmount":9,"budgetAmount":5}'`. No registro da função deve aparecer `cortaria`.
3. Para valer: `CORTE_SIMULADO=nao PROJETO=<id> CONTA_DE_FATURAMENTO=<id> bash nuvem/montar.sh corte`.
4. **Teste de verdade, uma vez:** publique a mesma mensagem, veja o projeto ficar sem faturamento e ligue-o de novo em *Faturamento > Meus projetos*. Se não desligar, pare aqui.

### 3. Banco e endereços de teste
Você cria:
- no Neon, um banco (ou *branch*) **vazio** para o teste;
- na Cloudflare, dois endereços de teste, cada um com aplicação própria no Access (um como o app, outro como o conector).

### 4. A senha do servidor
No Cloud Shell, `nano /tmp/servidor.env` e escreva uma linha `NOME=valor` por variável: o **banco de teste** em `ESTUDOS_BANCO_URL` e as variáveis do Access (as do README) com os endereços e AUDs de teste. **Deixe de fora** `ESTUDOS_AVISO_SERVIDOR_URL` (o teste esconderia uma queda do notebook) e a chave do lembrete de verdade.

```
gcloud secrets versions add sabia-servidor --project=<id> --data-file=/tmp/servidor.env
rm /tmp/servidor.env
```
O gratuito são 6 versões ativas: depois de trocar, destrua a anterior (`gcloud secrets versions destroy <n> --secret=sabia-servidor`).

### 5. Primeira publicação
Em *GitHub > Actions > Publicar na nuvem > Run workflow*, **desmarque "Fazer a cópia do banco"**. A cópia só existe depois da virada: antes disso, um banco de teste poderia gravar no lugar das cópias verdadeiras.

### 6. O Worker
Pelo painel da Cloudflare, sem instalar nada. No Cloud Shell:

```
PROJETO=<id> bash nuvem/montar.sh porta
gcloud iam service-accounts keys create /tmp/porta.json --iam-account=sabia-porta@<id>.iam.gserviceaccount.com
python3 -c 'import json;print(json.dumps(json.load(open("/tmp/porta.json"))))'
```

No painel:
1. *Workers & Pages* > *Create* > modelo *Hello World*, com o nome `sabia-porta`, e *Deploy*.
2. *Edit code*: apague o que há, cole o conteúdo de [`nuvem/worker/worker.mjs`](../nuvem/worker/worker.mjs) (no GitHub, o botão de copiar o arquivo) e *Deploy*.
3. *Settings* > *Domains & Routes*: **desligue** `workers.dev` e *Preview URLs*.
4. *Settings* > *Variables and Secrets*: adicione, do tipo **Secret**, `ORIGEM` (o endereço que o `montar.sh porta` imprimiu), `ENDERECO_DO_MCP` (só o nome, sem `https://`) e `CONTA_DE_SERVICO` (a linha que o último comando imprimiu).
5. Em *Domains & Routes*, adicione a rota `<endereço de teste>/*`, com falha **fechada** (*fail closed*).

Volte ao Cloud Shell, `rm /tmp/porta.json` e `clear`.

Quando o `worker.mjs` mudar no repositório, repita o passo 2.

### 7. Medir
Só se passa adiante se, no iPhone:
- [ ] responder um card com o servidor acordado não parecer mais lento;
- [ ] a primeira abertura depois de parado levar até 10 segundos;
- [ ] o uso projetado para o mês ficar abaixo de um terço da cota;
- [ ] ChatGPT e Claude usarem o conector sem deixar conexão aberta.

## Etapa 3: virar

Num dia em que dê para testar em seguida.

1. Troque o `sabia-servidor` pela configuração de verdade (banco, Access, lembrete, aviso, porta das rotinas), a partir da nota guardada no gerenciador de senhas.
2. Crie o segredo da cópia, com `ESTUDOS_BANCO_URL`, as quatro `ESTUDOS_R2_*` e `ESTUDOS_AVISO_COPIA_URL` num arquivo `/tmp/copia.env`:
   ```
   gcloud secrets create sabia-copia --project=<id> --replication-policy=user-managed --locations=southamerica-east1 --data-file=/tmp/copia.env
   rm /tmp/copia.env
   gcloud secrets add-iam-policy-binding sabia-copia --project=<id> --member=serviceAccount:sabia-copia@<id>.iam.gserviceaccount.com --role=roles/secretmanager.secretAccessor
   ```
3. **Corte o notebook pelo lado da nuvem**, sem precisar dele ligado. Assim nada roda em dobro, mesmo que ele volte a ligar:
   - no Neon, redefina a senha do banco (*Reset password*) e use a nova nos dois arquivos;
   - no R2, crie um token novo para a cópia e **apague o antigo**;
   - no healthchecks.io, crie **dois checks novos** (servidor e cópia) e use os endereços novos.

   A `ESTUDOS_LEMBRETE_CHAVE` continua a mesma, para os aparelhos não precisarem ligar o lembrete de novo.
4. Publique (agora **com** a cópia marcada).
5. Troque o segredo `ENDERECO_DO_MCP` do Worker e ligue as rotas nos endereços de verdade (app, conector e rotinas).
6. Crie as agendas:
   ```
   PROJETO=<id> ROTINAS_URL=https://<rotinas> ARQUIVO_DAS_CREDENCIAIS=/tmp/rotinas.env bash nuvem/montar.sh rotinas
   ```
   `/tmp/rotinas.env` tem as linhas `ID=...` e `SEGREDO=...` da credencial de máquina. Apague depois. Elas ficam guardadas na agenda do Google, visíveis a quem tem acesso ao projeto.
7. No healthchecks.io, o check novo do servidor leva período de 1 hora e tolerância de 30 minutos. Pause os dois antigos.
8. Apague o túnel no painel da Cloudflare depois das duas semanas da etapa 4, não antes: até lá ele é a volta.
9. **Conferência:** depende da [ADR 0069](adr/0069-conferencia-fora-do-notebook.md), ainda proposta. Enquanto ela não for decidida e feita, desligue o segundo interruptor na PWA, ou os cards que dependem dela ficam esperando.

## Testar a restauração da cópia
De vez em quando, e logo depois da virada. No Cloud Shell, na pasta `plataforma-estudos`:

```
pip install --user uv
umask 077
gcloud secrets versions access latest --secret=sabia-copia > /tmp/copia.env
python3 -m uv run --no-dev python scripts/copiar.py testar --ambiente /tmp/copia.env
rm /tmp/copia.env
```
Ele baixa a cópia mais nova, restaura num Postgres descartável e compara a contagem de cada tabela.

## Voltar atrás
- **Uma versão ruim:** `gcloud run services update-traffic sabia --to-revisions=<revisão anterior>=100 --region=southamerica-east1`. A migração do banco não é desfeita.
- **A mudança inteira** (precisa do notebook funcionando): tire as rotas do Worker (os endereços voltam a cair no túnel), pause as duas agendas (`gcloud scheduler jobs pause`), ponha no `ambiente.env` do notebook a senha nova do banco, o token novo do R2 e os checks novos, rode `scripts/atualizar.py` (para acompanhar as migrações) e religue o serviço e as tarefas.

## Etapa 4
Depois de duas semanas sem problema, apague o túnel e a aplicação dele no painel da Cloudflare. Se o notebook estiver à mão, remova os serviços e tarefas do Windows; se não, não faz falta: ele já não alcança o banco nem as cópias.

## O que sobra no notebook

| Hoje no notebook | Depois |
|---|---|
| Servidor e túnel | Cloud Run e Worker |
| Atualizar a versão (`atualizar.py`) | *Publicar na nuvem*, no GitHub |
| Cópia diária | tarefa do Cloud Run |
| Teste de restauração | Cloud Shell, pelo passo acima |
| Lembrete e sinal de vida | Cloud Scheduler e o próprio servidor |
| Senhas do `ambiente.env` | cofre do Google, e a cópia no seu gerenciador |
| Conferência pelo Opus | **ainda sem lugar:** ADR 0069 |

Fora a conferência, nada.
