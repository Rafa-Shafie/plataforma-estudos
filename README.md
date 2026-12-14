# Plataforma de Estudos

Sistema pessoal que mede o conhecimento ao longo da vida, como um grafo de conceitos, e leva ao estudo com técnicas bem fundamentadas (recuperação e espaçamento). Usuário único. Nome a definir.

- **O que foi decidido:** [docs/briefing.md](docs/briefing.md) (seção 0 primeiro) e [docs/adr/](docs/adr/).
- **Regras para o agente que constrói:** [CLAUDE.md](CLAUDE.md).
- **Linguagem do domínio:** [docs/dominio/glossario.md](docs/dominio/glossario.md) e [docs/dominio/mapa-de-contextos.md](docs/dominio/mapa-de-contextos.md).

Fase atual: **F0 (Fundação)**. Esqueleto, regras e CI; sem regra de negócio.

## Como rodar

Requer [uv](https://docs.astral.sh/uv/) (instala o Python 3.12 do `.python-version`).

```
uv sync
uv run python scripts/ci.py
```

`scripts/ci.py` é a fonte única do CI (local e GitHub Actions): `ruff check`, `ruff format --check`, `mypy --strict`, `import-linter`, `pytest`. Para na primeira falha.

### Com o Postgres (Docker)

Os testes que usam um Postgres de verdade ficam fora do padrão, porque precisam do Docker rodando. O GitHub sempre os executa; na sua máquina:

```
uv run python scripts/ci.py --integracao
```

Para ter um banco de desenvolvimento (porta 5432, só no localhost) e criar as tabelas:

```
docker compose up -d banco
$env:ESTUDOS_BANCO_URL = "postgresql+psycopg://estudos:estudos@127.0.0.1:5432/estudos"
uv run alembic upgrade head
```

**Depois de atualizar o projeto, rode essas três linhas de novo.** O `alembic upgrade head` aplica só o que falta e não apaga dados; sem ele, o código novo pode procurar uma coluna que o seu banco ainda não tem.

Use `127.0.0.1` e não `localhost` na URL: no Windows, `localhost` tenta o IPv6 primeiro e cada conexão demora cerca de 9 segundos. Se o terminal disser que o `uv` não existe, feche o VS Code por completo e abra de novo: um terminal só enxerga programas instalados antes de ele abrir.

### API local

Com o banco de desenvolvimento no ar e migrado (acima):

```
uv run python scripts/servir.py
```

A API escuta só no próprio computador e, aqui, não pede login (ADR 0023). Abra **`http://127.0.0.1:8000/docs`**: a página lista as rotas e deixa experimentar cada uma (botão *Try it out*, depois *Execute*). A raiz (`http://127.0.0.1:8000/`) mostra a PWA, se ela já tiver sido compilada (abaixo); sem isso, responde "Not Found".

Configuração por variáveis de ambiente (só a primeira é obrigatória):

| Variável | Padrão |
|---|---|
| `ESTUDOS_BANCO_URL` | (obrigatória) |
| `ESTUDOS_LIMITE_DE_NOVOS` | Meta de `10` cards novos por dia |
| `ESTUDOS_FUSO` | `America/Sao_Paulo` |
| `ESTUDOS_VIRADA_DO_DIA` | `03:00` |
| `ESTUDOS_RETENCAO_DESEJADA` | `0.9` |
| `ESTUDOS_PASTA_DO_FRONT` | `web/dist` (a PWA compilada) |

#### Login de quem vem de fora (Cloudflare Access, ADR 0028)

O que chega pela internet (pelo túnel) só entra com o login do Access, que o próprio servidor confere. O login do MCP (ChatGPT e Claude) só abre `/mcp`; o da PWA abre o resto. **Sem as variáveis abaixo, nada de fora entra.** Defina as cinco ou nenhuma:

| Variável | O que é |
|---|---|
| `ESTUDOS_ACCESS_EQUIPE` | domínio da equipe no Zero Trust (`<equipe>.cloudflareaccess.com`) |
| `ESTUDOS_ACCESS_PWA_ENDERECO` | endereço público da PWA |
| `ESTUDOS_ACCESS_PWA_AUD` | *Application Audience (AUD) Tag* da aplicação da PWA no Access |
| `ESTUDOS_ACCESS_MCP_ENDERECO` | endereço público do MCP |
| `ESTUDOS_ACCESS_MCP_AUD` | *Application Audience (AUD) Tag* da aplicação do MCP |

Um pedido recusado aparece no terminal do servidor com o motivo.

Mudou uma rota, uma ferramenta do MCP ou um formato de resposta? Regere os esquemas e os tipos do front (um teste falha se esquecer): `uv run python scripts/exportar_openapi.py` e, em `web/`, `npm run gerar:tipos`.

### MCP (ChatGPT e Claude)

O mesmo programa atende o MCP em `/mcp` (Streamable HTTP). Nenhuma ferramenta aprova, suspende nem liga a automação (ADR 0027 e 0042):

| Ferramenta | O que faz |
|---|---|
| `consultar_conceitos` | busca o que já existe, com as frentes dos cards |
| `listar_propostas` | o que espera a sua decisão |
| `registrar_despejo` | guarda o que você lembrou de uma aula e propõe conceitos e cards |
| `propor_cards` | propõe cards para um conceito que já existe |
| `consultar_revisoes` | só leitura: vencidos, novos de hoje e o que está agendado, por conceito |
| `consultar_historico` | só leitura: as revisões feitas num período, com id e instante |
| `resumo_de_estudo` | só leitura: contagens por dia, nota e área, onde houve mais erro e quantos cards entraram na revisão |
| `consultar_despejos` | só leitura: os despejos de um período, sem o texto |
| `consultar_fila_de_aprendizado` | só leitura: o que falta estudar, em ordem (ADR 0047) |
| `registrar_na_fila_de_aprendizado` | anota o que falta estudar; não cria conceito nem card |

Com a **aprovação automática** ligada na PWA, o que `registrar_despejo` e `propor_cards` criam entra direto na revisão, salvo o que as conferências seguram; a resposta diz quantos entraram e por que os outros ficaram (ADR 0042).

As ferramentas de leitura nunca devolvem o verso de um card (ADR 0043). Num despejo, conceito de mesmo nome e área de um existente é reaproveitado, e a resposta avisa (ADR 0040). De fora, o conector só entra com o login do MCP (abaixo). O guia para entregar a um assistente e o plano das integrações estão em [`docs/integracoes/`](docs/integracoes/README.md).

### PWA (revisão e aprovação)

Precisa do Node 24 (`web/.nvmrc`). Na primeira vez, em `web/`: `npm ci`.

- **Usar:** na raiz do projeto, `npm --prefix web run build`; depois suba a API (acima) e abra **`http://127.0.0.1:8000/`**. As duas coisas num comando só: `npm --prefix web run build; uv run python scripts/servir.py`. O build só precisa ser refeito quando a PWA muda.
  - Aba **Revisar:** barra de espaço mostra a resposta; teclas 1 a 4 dão a nota (errei, difícil, bom, fácil). Card com erro: **"Está errado"** tira da revisão na hora, sem apagar.
  - Aba **Progresso:** quantas respostas hoje, na semana, no mês e no ano; o acerto por área, conceito e grau de confiança; e o que você achava que sabia (ADR 0049). De 15/12 a 15/01 ela chama para a **retrospectiva do ano** (ADR 0051).
  - Aba **Aprender:** o que falta estudar, com o porquê e a origem. Você muda a prioridade (alta, média, baixa) e o andamento (pendente, em estudo, estudado, adiado). Nada ali vira card sozinho (ADR 0047). **Descartar** tira da fila um assunto que você não quer, com volta, e o assistente não o registra de novo (ADR 0050).
  - Aba **Aprovar:** o que foi proposto, por conceito. "Aprovar tudo" aprova o conceito e os cards dele de uma vez; dá para editar ou descartar antes. "Novo conceito" cria um conceito com cards (nasce proposto). O nível do conceito (básico, intermediário, avançado) é opcional e pode ser corrigido ao editar.
  - Na mesma aba: o interruptor **Aprovação automática** (desligado de fábrica), o motivo de cada card que ficou na fila, **"Aprovar tudo o que espera"** (com volta, enquanto os cards não forem vistos), **Entrou sozinho** (últimos 7 dias) e **Fora da revisão**, onde se corrige e devolve um card (ADR 0031 e 0042).
- **Desenvolver:** com a API no ar, em `web/`, `npm run dev` e abra `http://127.0.0.1:5173/` (o Vite repassa `/api` para a API).
- **Travas do front:** `npm run verificar` (ESLint, tsc, Prettier, Vitest e build). O GitHub roda o mesmo num job próprio.

No iPhone, só depois da fatia 7 (HTTPS e endereço público, ADR 0024).

### Produção no notebook (ADR 0041)

A cópia que o Rafael usa fica em `C:\Estudos\`, separada da pasta de trabalho:

| Pasta | O que é |
|---|---|
| `app\` | clone da `main`, com o `.venv` e a PWA compilada |
| `config\ambiente.env` | a configuração e as senhas, uma linha `NOME=valor` por variável (as das tabelas acima) |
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

#### Serviços do Windows

Uma vez só: baixe o `WinSW.NET461.exe` da versão 2.12.0 (github.com/winsw/winsw/releases) para `C:\Estudos\servicos\` e dê dois cliques em `C:\Estudos\app\scripts\windows\instalar.cmd`, que pede permissão de administrador. Precisa do `cloudflared` instalado e do túnel já configurado em `%USERPROFILE%\.cloudflared`.

O instalador:

- cria os serviços `estudos-api` e `estudos-tunel`, que ligam com o Windows (início atrasado) e voltam se caírem, cada um com uma conta própria sem senha;
- copia a configuração e a credencial do túnel para `config\tunel\`;
- fecha `C:\Estudos` para outros usuários do computador; cada serviço lê só o que é dele;
- recria as tarefas da cópia diária e do sinal de vida para rodarem mesmo sem ninguém logado;
- ajusta a energia: na tomada, o notebook não suspende nem hiberna, nem ao fechar a tampa;
- confere se o servidor e o túnel responderam e guarda o registro em `logs\instalacao.log`.

Rodar de novo não estraga nada, e é o que se faz quando os arquivos de `scripts\windows\servicos\` mudam. Para desfazer os serviços e a tarefa (as opções de energia ficam), rode `instalar_servicos.ps1 -Remover` num PowerShell de administrador. Parar e ligar não pede administrador: `Stop-Service estudos-api` e `Start-Service estudos-api`.

#### Cópia diária no R2

Precisa das ferramentas de linha de comando do PostgreSQL 18 (`pg_dump` e `pg_restore`) e, no `ambiente.env`, das variáveis `ESTUDOS_R2_ENDERECO`, `ESTUDOS_R2_BUCKET`, `ESTUDOS_R2_CHAVE` e `ESTUDOS_R2_SEGREDO` (um token do R2 só para o bucket). A partir de `C:\Estudos\app`:

```
.venv\Scripts\python.exe scripts\copiar.py fazer  --ambiente C:\Estudos\config\ambiente.env
.venv\Scripts\python.exe scripts\copiar.py testar --ambiente C:\Estudos\config\ambiente.env
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_copia.ps1
```

`testar` baixa a cópia mais nova, restaura num Postgres descartável (precisa do Docker) e compara a contagem de cada tabela. O que a tarefa agendada fez fica em `C:\Estudos\logs\copia.log`. Ficam no R2 as 30 últimas cópias e a primeira de cada mês.

Para voltar a uma cópia: baixe o arquivo no painel do R2 e rode `pg_restore --no-owner --no-privileges --exit-on-error -d "<url de um banco vazio>" arquivo.dump`.

#### Aviso de queda (healthchecks.io)

Duas variáveis no `ambiente.env`, cada uma com o endereço `https://hc-ping.com/...` de um check (trate como senha): `ESTUDOS_AVISO_SERVIDOR_URL` (período 5 minutos, tolerância 10) e `ESTUDOS_AVISO_COPIA_URL` (período 1 dia, tolerância 6 horas). A tarefa "Estudos - sinal de vida" roda a cada 5 minutos, confere `/api/saude` e a conexão do túnel (`/ready`) e manda o sinal; se algo falhar, manda o sinal de falha, que avisa na hora. A cópia diária manda o dela ao terminar, ou o de falha. Se o notebook desligar, o sinal para de chegar e o healthchecks.io manda o e-mail. O sinal não consulta o banco e não leva dado nenhum. Sem as variáveis, nada acontece.

```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows\agendar_aviso.ps1
```

O que deu errado fica em `C:\Estudos\logs\aviso.log` (nunca o endereço).

## Arquitetura em uma frase

Monólito modular com 4 contextos (Conhecimento, Prática, Avaliação, Ingestão), cada um em `dominio/`, `aplicacao/`, `adaptadores/` e `contratos/`. As dependências entre camadas e entre contextos são verificadas pelo `import-linter` (`.importlinter`), então um import proibido reprova o build.
