# CLAUDE.md — Plataforma de Estudos

Fonte do que foi decidido: `docs/briefing.md` (seção 0 primeiro), `docs/briefing-v1.2-adendo.md` (onde divergir do briefing, vale o adendo; anexo: `docs/grade-estacio.md`) e `docs/adr/` (onde uma ADR aceita divergir dos dois, vale a ADR). Não contradiga nada disso sem dizer por quê e sem ADR nova.
Fase atual: **F1 (Revisão)**, no ar. Falta a semana de revisão diária no iPhone, que fecha a fase. A **F2** começou pela prévia do intervalo e o desfazer (ADR 0032 e 0052), o diário de dúvidas (ADR 0053), o caderno de erros (ADR 0054) e os cards de múltipla escolha e de termo (ADR 0056). O lembrete diário no iPhone (ADR 0055) ajuda a fechar a F1.

## Papel
- O Rafael **não escreve código**: orienta, aprova planos e ADRs e usa. As decisões de domínio são dele.
- Antes de codar algo não trivial: plano curto e aprovação. Decisão nova ou alterada vira ADR (status "proposta" até o ok).
- Responda em português. Nunca diga "pronto" sem ter rodado o CI e visto passar.

## Arquitetura (garantida por `.importlinter`, não por confiança)
Monólito modular com 5 contextos em `src/estudos/`: `conhecimento`, `pratica`, `avaliacao`, `ingestao`, `curriculo` (ADR 0061). Cada um tem:
- `dominio/`: regra de negócio pura. Só stdlib e `estudos.compartilhado`.
- `aplicacao/`: casos de uso e portas (`portas.py`). Sem framework, banco ou biblioteca de algoritmo.
- `adaptadores/entrada` (REST, MCP, tarefas) e `adaptadores/saida` (Postgres, Neo4j, FSRS...): implementam portas, **sem regra de negócio**.
- `contratos/`: eventos, DTOs e consultas publicados. **Única parte que outro contexto pode importar.**

Fora dos contextos: `compartilhado/` (núcleo mínimo, stdlib) e `plataforma/` (raiz de composição: FastAPI, MCP, injeção; é o único lugar que liga tudo; ninguém a importa).

Dependências: `adaptadores → aplicacao → dominio`. Entre contextos, só via `contratos` e eventos em processo. Mapa completo em `docs/dominio/mapa-de-contextos.md`.
PWA (REST) e MCP são duas portas de entrada para os **mesmos** casos de uso.

## Linguagem ubíqua
- Os termos de `docs/dominio/glossario.md` valem em conversa, docs e código. Termo novo entra no glossário antes do código.
- Identificadores em português sem acento: `Conceito`, `Card`, `registrar_revisao`, `EstimadorDeDominio`. Inglês só para termos de framework (`router`, `session`).
- "Domínio" é ambíguo: a camada é `dominio/`; o quanto se sabe de um conceito é sempre `DominioDoConceito` / `EstimadorDeDominio`.
- Documentos e docstrings em português com acento; nomes de arquivo e pacote sem acento.

## Como testar
- Antes de concluir qualquer tarefa: `uv run python scripts/ci.py` (ruff check, ruff format --check, mypy --strict, import-linter, pytest). Para na primeira falha.
- Domínio e aplicação: testes **sem banco e sem mock de infraestrutura**; use fakes escritos à mão das portas. Propriedades do agendador com Hypothesis.
- Adaptadores: banco real via Testcontainers, marcados `pytest.mark.integracao`. Rodam com `uv run python scripts/ci.py --integracao` (precisa do Docker; o CI do GitHub sempre roda). Antes de dizer "pronto" numa mudança de banco, rode com `--integracao`.
- Front (`web/`): `npm run verificar` (ESLint, tsc, Prettier, Vitest e build); o GitHub roda num job próprio. Mudou a API: `uv run python scripts/exportar_openapi.py` e `npm run gerar:tipos` (testes acusam se esquecer).
- Todo repositório novo entra no teste de contrato (`tests/<contexto>/contrato_repositorios.py`), rodando contra o fake e contra o Postgres.
- Mudou uma tabela: escreva a migração em `migracoes/versions/`. O teste de integração acusa se o banco migrado divergir dos modelos.
- Tempo e acaso entram por porta (`Relogio`); testes injetam relógio fixo.
- `tests/arquitetura/test_sentinela.py` prova que os contratos barram violações. Se ele quebrar, um contrato foi afrouxado: **pare e avise o Rafael**.
- Mudança de comportamento exige teste que falhava antes.

## Nunca
- **LLM calcular métrica, plano da semana ou previsão de nota.** O determinístico é código; o LLM conversa, corrige e propõe (ADR 0008).
- **Domínio ou aplicação importar adaptador, framework, banco ou SDK** (ADR 0004).
- **Um contexto importar `dominio`, `aplicacao` ou `adaptadores` de outro** (só `contratos`).
- **Neo4j como fonte da verdade**, ou escrito fora do consumidor do outbox. A verdade é o Postgres (ADR 0006).
- Apagar conceito fino; tratar **tempo estudado** como métrica; mostrar previsão de nota como **número único** em vez de faixa.
- Chamar `datetime.now()`, `time.time()` ou `random` no núcleo (use as portas).
- Pôr regra de negócio em adaptador, rota REST ou ferramenta MCP.
- Guardar foto de prova, enunciado ou dado pessoal; dado real em fixture de teste.
- **Sem aprovação explícita do Rafael:** editar `.importlinter`, `.github/`, ADR já aceita, `.claude/` ou os contratos de teste; usar `# noqa`, `# type: ignore` ou `ignore_imports`; desligar etapa do CI; mudar configuração do GitHub.
- **Fluxo de git:** trabalho numa branch, commit, push da branch e PR são livres. Merge (`gh pr merge --squash --delete-branch`) só de trabalho com plano aprovado e **CI do GitHub verde** (`gh pr checks` antes). Nunca push na `main`, push forçado nem merge com `--admin` (o hook `scripts/hooks/proteger_travas.py` nega).
- Quando o CI barrar algo, corrija a causa. Não contorne a trava.

## Referências rápidas
- Briefing: `docs/briefing.md` · ADRs: `docs/adr/` · Glossário e mapa: `docs/dominio/`
- Fases: F0 fundação → F1 revisão (MVP) → F2 caderno de erros → F3 domínio e gargalos → F4 tutor e provas → F5 relatórios e passado → F6 personalização.
