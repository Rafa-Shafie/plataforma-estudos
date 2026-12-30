# Operação em produção

Como o Rafael roda o Sabiá no próprio notebook (Cloudflare Tunnel e Access na frente, Postgres no Neon, cópia diária no R2). Os endereços públicos e as senhas são configuração de quem hospeda; nada disso está no repositório. Para só desenvolver e testar, basta o [README](../README.md).

## Produção no notebook (ADR 0041)

A cópia que o Rafael usa fica em `C:\Estudos\`, separada da pasta de trabalho:

| Pasta | O que é |
|---|---|
| `app\` | clone da `main`, com o `.venv` e a PWA compilada |
| `config\ambiente.env` | a configuração e as senhas, uma linha `NOME=valor` por variável (as do README) |
| `python\` | o Python que a cópia usa, para não depender do perfil do usuário |
| `logs\` | registros do servidor |

Montar (uma vez), no PowerShell:

```
git clone https://github.com/Rafa-Shafie/plataforma-estudos C:\Estudos\app
$env:UV_PYTHON_INSTALL_DIR = "C:\Estudos\python"
cd C:\Estudos\app
uv sync --frozen --no-dev
npm --prefix web ci
npm --prefix web run build
```

Crie `C:\Estudos\config\ambiente.env` e deixe só o seu usuário com acesso. Subir o servidor e atualizar, a partir de `C:\Estudos\app`:

```
.venv\Scripts\python.exe -X utf8 scripts\servir.py --ambiente C:\Estudos\config\ambiente.env
.venv\Scripts\python.exe scripts\atualizar.py --ambiente C:\Estudos\config\ambiente.env
```

`atualizar.py` baixa a `main` (só avança), instala as dependências, recompila a PWA, faz uma cópia do banco e aplica as migrações. Com os serviços instalados, ele para a API antes de instalar e a liga de novo no fim, mesmo se algo falhar; sem eles, reiniciar o servidor é com quem rodou. Nunca edite nada dentro de `C:\Estudos\app`: o que muda vem da `main`.

### Serviços do Windows

Uma vez só: baixe o `WinSW.NET461.exe` da versão 2.12.0 (github.com/winsw/winsw/releases) para `C:\Estudos\servicos\` e dê dois cliques em `C:\Estudos\app\scripts\windows\instalar.cmd`, que pede permissão de administrador. Precisa do `cloudflared` instalado e do túnel já configurado em `%USERPROFILE%\.cloudflared`.

O instalador:

- cria os serviços `estudos-api` e `estudos-tunel`, que ligam com o Windows (início atrasado) e voltam se caírem, cada um com uma conta própria sem senha;
- copia a configuração e a credencial do túnel para `config\tunel\`;
- fecha `C:\Estudos` para outros usuários do computador; cada serviço lê só o que é dele;
- recria as tarefas da cópia diária e do sinal de vida para rodarem mesmo sem ninguém logado;
- ajusta a energia: o notebook não suspende sozinho, nem na bateria (ADR 0068); fechar a tampa só o suspende na bateria;
- confere se o servidor e o túnel responderam e guarda o registro em `logs\instalacao.log`.

Rodar de novo não estraga nada, e é o que se faz quando os arquivos de `scripts\windows\servicos\` mudam. Para desfazer os serviços e a tarefa (as opções de energia ficam), rode `instalar_servicos.ps1 -Remover` num PowerShell de administrador. Parar e ligar não pede administrador: `Stop-Service estudos-api` e `Start-Service estudos-api`.

### Cópia diária no R2

Precisa das ferramentas de linha de comando do PostgreSQL 18 (`pg_dump` e `pg_restore`) e, no `ambiente.env`, das variáveis `ESTUDOS_R2_ENDERECO`, `ESTUDOS_R2_BUCKET`, `ESTUDOS_R2_CHAVE` e `ESTUDOS_R2_SEGREDO` (um token do R2 só para o bucket). A partir de `C:\Estudos\app`:

```
.venv\Scripts\python.exe scripts\copiar.py fazer  --ambiente C:\Estudos\config\ambiente.env
.venv\Scripts\python.exe scripts\copiar.py testar --ambiente C:\Estudos\config\ambiente.env
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_copia.ps1
```

`testar` baixa a cópia mais nova, restaura num Postgres descartável (só precisa do Docker) e compara a contagem de cada tabela. O que a tarefa agendada fez fica em `C:\Estudos\logs\copia.log`. Ficam no R2 as 30 últimas cópias e a primeira de cada mês.

Para voltar a uma cópia: baixe o arquivo no painel do R2 e rode `pg_restore --no-owner --no-privileges --exit-on-error -d "<url de um banco vazio>" arquivo.dump`.

### Lembrete de revisão no iPhone

Uma vez só, para criar a chave do servidor no arquivo de configuração (ela não aparece na tela) e a tarefa de hora em hora:

```
.venv\Scripts\python.exe scripts\criar_chave_do_lembrete.py --ambiente C:\Estudos\config\ambiente.env
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_lembrete.ps1
```

Depois de criar a chave, religue o servidor. No iPhone, abra o app pelo ícone da tela de início, toque em **Lembrete** no alto da revisão, ligue e mande um aviso de teste. Trocar a chave desliga todos os aparelhos. O que saiu e o que deu errado ficam em `C:\Estudos\logs\lembrete.log` (ADR 0055).

### Aviso de queda (healthchecks.io)

Duas variáveis no `ambiente.env`, cada uma com o endereço `https://hc-ping.com/...` de um check (trate como senha): `ESTUDOS_AVISO_SERVIDOR_URL` (período 5 minutos, tolerância 10) e `ESTUDOS_AVISO_COPIA_URL` (período 1 dia, tolerância 6 horas). A tarefa "Estudos - sinal de vida" roda a cada 5 minutos, confere `/api/saude` e a conexão do túnel (`/ready`) e manda o sinal; se algo falhar, manda o sinal de falha, que avisa na hora. A cópia diária manda o dela ao terminar, ou o de falha. Se o notebook desligar, o sinal para de chegar e o healthchecks.io manda o e-mail. O sinal não consulta o banco e não leva dado nenhum. Sem as variáveis, nada acontece.

```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_aviso.ps1
```

O que deu errado fica em `C:\Estudos\logs\aviso.log` (nunca o endereço).

### Painel (ADR 0066)

O app Painel lê só a contagem de revisões por dia, em `GET /api/integracoes/painel/dias`. A porta tem aplicação própria no Access; o AUD dela vai em `ESTUDOS_ACCESS_PAINEL_AUD` no `ambiente.env`. Sem a variável, o caminho recusa todo pedido de fora. O passo a passo está em [integracoes/painel.md](integracoes/painel.md).

## Na nuvem (em preparo, ADR 0065)

A conta e o projeto no Google são criados pelo Rafael, com o [guia passo a passo](guia-google-cloud.md). O teste e a virada estão em [nuvem.md](nuvem.md).

O Sabiá ainda roda no notebook, como descrito acima. Já existe, sem uso em produção:

- **A imagem** (`Dockerfile`): `docker build -t sabia .` monta PWA, API e MCP. A mesma imagem faz a cópia diária e as migrações. Só entra nela o que `.dockerignore` libera; senha, nunca.
- **O modo nuvem** (`ESTUDOS_NUVEM=sim`, sempre ligado na imagem): não existe pedido local, o login do Access é obrigatório e o endereço público vem do Worker, no cabeçalho `X-Sabia-Endereco`. O `GET` do MCP é recusado, para nenhuma conexão ficar aberta gastando a cota.
- **A porta das rotinas:** `ESTUDOS_ACCESS_ROTINAS_ENDERECO` e `ESTUDOS_ACCESS_ROTINAS_AUD` no servidor. Só abre a conferência e o envio do lembrete.
- **A conferência pela nuvem:** `scripts/conferir.py --ambiente <arquivo>`, com `ESTUDOS_ROTINAS_URL`, `ESTUDOS_ROTINAS_ID` e `ESTUDOS_ROTINAS_SEGREDO` no arquivo. Sem elas, continua falando com o servidor do notebook.
- **O aviso de queda:** no modo nuvem, o próprio servidor manda o sinal ao fim de cada rodada do lembrete.
