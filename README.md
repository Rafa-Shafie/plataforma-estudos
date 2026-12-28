# Sabiá — plataforma de estudos

Plataforma pessoal de estudo por recuperação de memória: cards com repetição espaçada (FSRS), de uso individual, que mostram o que você sabe de verdade e o que falta estudar.

## Experimente

Só precisa do [Docker](https://docs.docker.com/get-started/get-docker/). Não pede conta nem senha.

```
git clone https://github.com/Rafa-Shafie/plataforma-estudos.git
cd plataforma-estudos
docker compose -f demonstracao.yml up --build
```

Quando aparecer "Demonstração no ar", abra **`http://127.0.0.1:8000`** e toque em **Entrar sem login**. Há cards de tecnologia e de inglês para revisar, propostas para aprovar e um pouco de histórico. A primeira vez leva alguns minutos para montar.

Os dados são inventados e somem ao desligar (Ctrl+C). A porta só abre no seu computador ([ADR 0067](docs/adr/0067-demonstracao-com-um-comando.md)). Porta 8000 ocupada? Antes do último comando, `export PORTA=8010` (no PowerShell, `$env:PORTA=8010`) e abra a porta 8010.

<p>
  <img src="docs/imagens/demo-entrada.png" width="200" alt="Tela de início da demonstração, com o botão Entrar sem login">
  <img src="docs/imagens/demo-revisar.png" width="200" alt="Um card esperando a resposta, com o grau de confiança">
  <img src="docs/imagens/demo-resposta.png" width="200" alt="A resposta revelada e as notas">
  <img src="docs/imagens/demo-progresso.png" width="200" alt="A aba Progresso">
</p>

## Problema e motivação

Estudar relendo dá a sensação de saber sem prova de que se sabe. O que a ciência da aprendizagem sustenta é outra coisa: **tentar lembrar antes de ver a resposta** (recuperação) e **voltar no momento certo** (espaçamento). A ideia do projeto é fazer isso sobre tudo o que se estuda ao longo da vida, medindo o conhecimento por **conceito**, não por tempo gasto.

Por isso o Sabiá:
- agenda a revisão de cada card, **só mostra a resposta depois de você tentar lembrar** e deixa marcar antes o quanto você achava que sabia;
- mede acerto por área, conceito e grau de confiança (a aba Progresso e a retrospectiva do ano), nunca o tempo estudado;
- liga os conceitos por **pré-requisitos**, diz o quanto de evidência há sobre cada um e revisa a base antes do assunto que depende dela;
- aceita que assistentes de IA (ChatGPT, Claude) **anotem o que falta aprender e as suas dúvidas e proponham conteúdo**, sem poder de aprovar nada por conta própria.

É um projeto de uso pessoal (usuário único, ADR 0001), mantido em público porque as decisões e o jeito de construir são parte do valor: cada decisão relevante tem uma ADR em [`docs/adr/`](docs/adr/).

## As decisões que defendo

1. **Monólito modular com núcleo hexagonal, verificado por ferramenta.** Cinco contextos (Conhecimento, Prática, Avaliação, Ingestão e Currículo), cada um em `dominio/`, `aplicacao/`, `adaptadores/` e `contratos/`. O domínio e a aplicação não importam framework, banco nem SDK; um contexto só enxerga outro pelos `contratos`. Quem garante isso é o `import-linter` (`.importlinter`), e um import proibido reprova o build. ([ADR 0003](docs/adr/0003-monolito-modular-hexagonal.md), [0004](docs/adr/0004-arquitetura-garantida-por-ferramenta.md), [0005](docs/adr/0005-integracao-entre-contextos.md), [0061](docs/adr/0061-primeiro-corte-do-curriculo.md))
2. **Postgres é a fonte da verdade; Neo4j, quando entrar, será só uma projeção reconstruível, alimentada por outbox.** Os eventos são gravados na mesma transação do dado; nada escreverá no grafo fora do consumidor do outbox. Hoje o outbox já alimenta o modelo de leitura de Avaliação (Progresso). O consumidor do Neo4j ainda **não existe**: os pré-requisitos vivem no Postgres, onde uma consulta recursiva basta neste tamanho. ([ADR 0006](docs/adr/0006-postgres-verdade-neo4j-projecao.md), [0062](docs/adr/0062-primeiro-corte-do-grafo.md))
3. **Métrica, plano e previsão de nota são calculados por código, nunca por LLM.** O determinístico é código testado; o LLM conversa, corrige e propõe. Quando houver previsão de nota, ela será sempre uma faixa, nunca um número único. ([ADR 0008](docs/adr/0008-llm-nunca-calcula.md), [0015](docs/adr/0015-previsao-de-nota-em-faixa.md))
4. **O assistente nunca aprova.** Nenhuma ferramenta do MCP aprova, edita, apaga, suspende, muda intervalo nem liga a automação, e as de leitura nunca devolvem o verso de um card. Cards e conceitos que ele cria são propostas, e resultado de lista ou simulado espera confirmação: quem decide é quem estuda, na PWA. Fila de aprendizado, dúvidas, cursos e pré-requisitos entram direto, porque não criam card nenhum. Se a pessoa ligar a "Aprovação automática" (desligada de fábrica), o que passa nas conferências entra direto na revisão; o assistente não consegue ligá-la. A PWA e o MCP são duas portas para os **mesmos** casos de uso. ([ADR 0010](docs/adr/0010-rest-e-mcp-mesmos-casos-de-uso.md), [0027](docs/adr/0027-ferramentas-do-mcp-na-f1.md), [0042](docs/adr/0042-aprovacao-automatica-por-politica.md), [0043](docs/adr/0043-leitura-da-atividade-no-mcp.md), [0061](docs/adr/0061-primeiro-corte-do-curriculo.md), [0062](docs/adr/0062-primeiro-corte-do-grafo.md))

## Arquitetura

```mermaid
flowchart LR
    pwa["PWA<br/>(React + Vite)"]
    ia["Assistentes de IA<br/>(ChatGPT, Claude)"]

    subgraph app["Aplicação (FastAPI, raiz de composição em plataforma/)"]
        rest["REST<br/>/api"]
        mcp["MCP<br/>/mcp"]
        subgraph ctx["Contextos (dominio → aplicacao → adaptadores)"]
            conhecimento["Conhecimento"]
            pratica["Prática"]
            avaliacao["Avaliação"]
            ingestao["Ingestão"]
            curriculo["Currículo"]
        end
        rest --> ctx
        mcp --> ctx
    end

    pg[("Postgres<br/>fonte da verdade")]
    neo[("Neo4j<br/>projeção (planejada)")]

    pwa --> rest
    ia --> mcp
    ctx --> pg
    pg -. "outbox" .-> avaliacao
    pg -. "outbox" .-> neo
```

Entre os contextos só trafegam `contratos` e eventos em processo. Os mapas completos estão em [`docs/dominio/mapa-de-contextos.md`](docs/dominio/mapa-de-contextos.md) e no [glossário](docs/dominio/glossario.md). O que chega pela internet passa antes pelo Cloudflare Tunnel e pelo Access, e o próprio servidor confere o login (ADR 0026, 0028 e 0041).

## O que existe hoje

A revisão (F1) está no ar; falta a semana de revisão diária que fecha a fase. O caderno de erros e o que veio com ele (F2) também está no ar, à espera de uso. Do currículo (F3a) e do grafo (F3b) há um primeiro corte. Já funcionam:

- revisão de cards com agendamento FSRS, confiança antes de revelar, nota de quatro níveis com a prévia do intervalo, desfazer da última resposta e meta diária de cards novos;
- cards de pergunta e resposta, de múltipla escolha e de termo;
- aprovação do que foi proposto (conceitos e cards), com aprovação automática opcional, e um Arquivo para o que não se está estudando;
- cursos e disciplinas, com módulos, materiais e os conceitos que cada módulo cobre;
- espaços: áreas estudadas à parte (idiomas, por exemplo), cada um com fila, meta de cards novos e foco próprios;
- foco por área ou curso, que escolhe de onde vêm os cards novos;
- pré-requisitos entre conceitos, nível de evidência de cada um (não testado, pouca evidência, estimativa firme), aquecimento antes da revisão e aviso quando a base está fraca;
- fila de aprendizado (o que falta estudar);
- diário de dúvidas (perguntas de entendimento, abertas ou resolvidas);
- caderno de erros de listas, simulados e provas, com padrão de erro;
- aba Progresso e retrospectiva do ano;
- lembrete diário no iPhone, só quando há card para revisar;
- manual dentro do app, temas claro e escuro;
- servidor MCP para os assistentes consultarem, proporem e acrescentarem;
- rodar no notebook com serviços do Windows, cópia diária e aviso de queda ([`docs/operacao.md`](docs/operacao.md)).

Ainda **não** existem: grafo no Neo4j e mapa visual, estimativa de domínio por conceito e gargalos, orçamento e metas por importância, tutor, política de avaliação e previsão de nota, plano da semana, relatórios e importação de plano de ensino em PDF. O caminho está em [`docs/briefing.md`](docs/briefing.md) e no [adendo v1.2](docs/briefing-v1.2-adendo.md).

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

**O endereço real é configuração de quem hospeda**, não está no repositório. Nos documentos, `estudos.exemplo.com` (PWA e API) e `estudos-mcp.exemplo.com` (MCP) são só exemplos, como na [ADR 0026](docs/adr/0026-endereco-publico.md).

Mudou uma rota, uma ferramenta do MCP ou um formato de resposta? Regere os esquemas e os tipos do front (um teste falha se esquecer): `uv run python scripts/exportar_openapi.py` e, em `web/`, `npm run gerar:tipos`.

### MCP (ChatGPT e Claude)

O mesmo programa atende o MCP em `/mcp` (Streamable HTTP). Nenhuma ferramenta aprova, suspende nem liga a automação (ADR 0027 e 0042):

| Ferramenta | O que faz |
|---|---|
| `consultar_conceitos` | busca o que já existe, com as frentes dos cards |
| `listar_propostas` | o que espera a sua decisão |
| `registrar_despejo` | guarda o que você lembrou de uma aula e propõe conceitos e cards |
| `propor_cards` | propõe cards para um conceito que já existe (pergunta e resposta, múltipla escolha ou termo) |
| `consultar_revisoes` | só leitura: vencidos, novos de hoje e o que está agendado, por conceito |
| `consultar_historico` | só leitura: as revisões feitas num período, com id e instante |
| `resumo_de_estudo` | só leitura: contagens por dia, nota e área, onde houve mais erro e quantos cards entraram na revisão |
| `consultar_despejos` | só leitura: os despejos de um período, sem o texto |
| `consultar_fila_de_aprendizado` | só leitura: o que falta estudar, em ordem (ADR 0047) |
| `registrar_na_fila_de_aprendizado` | anota o que falta estudar; não cria conceito nem card |
| `consultar_duvidas` | só leitura: dúvidas abertas, resolvidas e recusadas (ADR 0053) |
| `registrar_duvida` | anota uma dúvida; só você a resolve ou descarta |
| `consultar_tentativas` | só leitura: o caderno de erros (ADR 0054) |
| `registrar_tentativa` | resultado de lista, simulado ou prova, sem enunciado; só conta depois que você confirma |
| `consultar_cursos` | só leitura: cursos, módulos e materiais (ADR 0061) |
| `registrar_curso` | monta ou completa um curso; entra direto e só acrescenta |
| `consultar_prerequisitos` | só leitura: as ligações e as que você tirou (ADR 0062) |
| `registrar_prerequisitos` | liga pré-requisitos entre conceitos que já existem; entra direto |

Com a **aprovação automática** ligada na PWA, o que `registrar_despejo` e `propor_cards` criam entra direto na revisão, salvo o que as conferências seguram; a resposta diz quantos entraram e por que os outros ficaram (ADR 0042).

As ferramentas de leitura nunca devolvem o verso de um card (ADR 0043). Num despejo, conceito de mesmo nome e área de um existente é reaproveitado, e a resposta avisa (ADR 0040). De fora, o conector só entra com o login do MCP (abaixo). O guia para entregar a um assistente e o plano das integrações estão em [`docs/integracoes/`](docs/integracoes/README.md).

### PWA (revisão e aprovação)

Precisa do Node 24 (`web/.nvmrc`). Na primeira vez, em `web/`: `npm ci`.

- **Usar:** na raiz do projeto, `npm --prefix web run build`; depois suba a API (acima) e abra **`http://127.0.0.1:8000/`**. As duas coisas num comando só: `npm --prefix web run build; uv run python scripts/servir.py`. O build só precisa ser refeito quando a PWA muda.
  - **Espaços:** o botão no alto de Revisar, Conceitos e Aprovar troca de espaço e mostra o que espera em cada um. Em **Gerenciar espaços** você cria, renomeia, ordena, muda a meta de cards novos e move áreas; o assistente não faz nada disso. Aprender e Progresso ainda mostram tudo junto (ADR 0064).
  - Aba **Revisar:** barra de espaço mostra a resposta; teclas 1 a 4 dão a nota (errei, difícil, bom, fácil), e cada botão diz em quanto tempo o card volta. Antes da fila pode vir um **Aquecimento**, com até 5 cards de pré-requisitos, que dá para pular; e o card avisa quando um pré-requisito nunca foi testado ou foi errado na última vez (ADR 0062). **Desfazer** (tecla Z) anula a última resposta, sem apagá-la (ADR 0032 e 0052). Card com erro: **"Está errado"** tira da revisão na hora, sem apagar. **“Não quero este assunto”** tira da revisão todos os cards do conceito, com volta (ADR 0060). **Lembrete**, no alto, liga o aviso diário no iPhone e escolhe a hora (ADR 0055).
  - Aba **Progresso:** quantas respostas hoje, na semana, no mês e no ano; o acerto por área, conceito e grau de confiança; e o que você achava que sabia (ADR 0049). De 15/12 a 15/01 ela chama para a **retrospectiva do ano** (ADR 0051).
  - Aba **Aprender:** o que falta estudar, com o porquê e a origem. Você muda a prioridade (alta, média, baixa) e o andamento (pendente, em estudo, estudado, adiado). Nada ali vira card sozinho (ADR 0047). **Descartar** tira da fila um assunto que você não quer, com volta, e o assistente não o registra de novo (ADR 0050). A chave no topo troca para **Dúvidas**: anote o que ficou sem entender, resolva escrevendo (se quiser) o que entendeu, reabra ou descarte. Dúvida não vira card nem entra no Progresso (ADR 0053). Há ainda **Cursos**: disciplinas e cursos com nível-alvo, módulos, materiais e conceitos; **Focar** num curso faz os cards novos virem dele (ADR 0061).
  - Aba **Conceitos:** busque um conceito aprovado, veja os cards e crie um novo; na página dele ficam os **pré-requisitos**, com o nível de evidência de cada ligação. **Focar** numa área faz os cards novos virem só das áreas em foco (ADR 0059).
  - **Erros** (chave no topo do Progresso): o que você erra em listas e simulados, por tipo e conceito; o mesmo tipo em 3 conceitos vira um padrão (ADR 0054). O Progresso lista também os **pré-requisitos com dificuldade** nos últimos 30 dias.
  - Aba **Aprovar:** o que foi proposto, por conceito. "Aprovar tudo" aprova o conceito e os cards dele de uma vez; dá para editar ou descartar antes. "Novo conceito" cria um conceito com cards (nasce proposto). O nível do conceito (básico, intermediário, avançado) é opcional e pode ser corrigido ao editar.
  - Na mesma aba: o interruptor **Aprovação automática** (desligado de fábrica), o motivo de cada card que **ficou de fora** (sem cobrar você, ADR 0060), **"Aprovar tudo o que espera"** (com volta, enquanto os cards não forem vistos), **Entrou sozinho** (últimos 7 dias) e **Fora da revisão**, onde se corrige e devolve um card (ADR 0031 e 0042). O **Arquivo** guarda áreas inteiras que você não está estudando (ADR 0045).
- **Desenvolver:** com a API no ar, em `web/`, `npm run dev` e abra `http://127.0.0.1:5173/` (o Vite repassa `/api` para a API).
- **Travas do front:** `npm run verificar` (ESLint, tsc, Prettier, Vitest e build). O GitHub roda o mesmo num job próprio.

No iPhone, a PWA se instala pelo endereço público, atrás do Cloudflare Access (ADR 0024, 0026 e 0041). Como colocar no ar está em [`docs/operacao.md`](docs/operacao.md).

## Construído com Claude Code

Este projeto é construído com o [Claude Code](https://claude.com/claude-code) **sob a minha orientação**. Eu não escrevo o código: defino o domínio, aprovo os planos e as ADRs e uso o sistema todo dia. O agente segue as regras de [`CLAUDE.md`](CLAUDE.md): plano curto e aprovação antes de qualquer coisa não trivial, decisão nova ou alterada vira ADR (proposta até o meu ok), e nada é dado como pronto sem o CI verde (`scripts/ci.py`). As travas de arquitetura (`import-linter`), de tipos (`mypy --strict`) e de testes valem para o agente tanto quanto para qualquer pessoa.

## Onde ler mais

- [`docs/briefing.md`](docs/briefing.md): o que foi decidido e o porquê (seção 0 primeiro), com o [adendo v1.2](docs/briefing-v1.2-adendo.md).
- [`docs/adr/`](docs/adr/): as decisões de arquitetura, uma por arquivo.
- [`docs/dominio/`](docs/dominio/): glossário e mapa de contextos.
- [`docs/integracoes/`](docs/integracoes/README.md): como os assistentes de IA se conectam.
- [`docs/operacao.md`](docs/operacao.md): rodar em produção.

## Licença

[MIT](LICENSE).
