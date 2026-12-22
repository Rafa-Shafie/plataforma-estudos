# 0061 — Primeiro corte do Currículo: curso, módulo, material e foco por curso

- **Status:** Aceita (2026-12-22; implementação adiada) · **Data:** 2026-12-22 · **Origem:** conversa com o Rafael em 2026-12-22 (disciplinas da faculdade e disciplinas que ele vai estudar por conta própria); detalha a ADR 0039 e a F3a do adendo v1.2

## Contexto
O Rafael tem dois grupos de disciplinas: as que fará pela faculdade, ainda sem grade oficial, e as que quer estudar por conta própria, com artigos, papers, vídeos, cursos e livros. Ele fará todas em algum momento, nenhuma agora. Hoje só existe a área, um texto no conceito (ADR 0035), e o foco é por área (ADR 0059).

## Decisão
1. **Nasce o contexto Currículo** (ADR 0039).
2. **Curso** é o nome único para disciplina e curso. Tem nome, origem (`faculdade`, `autoral`, `externo`), código opcional, nível-alvo e o modo "só acompanhar" (sem conceitos nem cards). `autoral` é o que o Rafael estuda por conta própria.
3. **Módulo** é a parte ordenada de um curso. Liga-se a conceitos, muitos para muitos; a ligação é do Currículo (ADR 0035). Ligar não cria conceito nem card.
4. **Material** é um link ou uma referência de um módulo: título, tipo (artigo, paper, vídeo, livro, curso, outro) e endereço opcional. Guarda-se a referência, nunca o texto.
5. **O assistente monta a estrutura e ela entra direto.** Duas ferramentas do MCP: `registrar_curso` (curso, módulos e materiais) e `consultar_cursos`. O Rafael edita e tira o que não quiser, com volta. O assistente não apaga nem muda o que já existe; só acrescenta. Isto diverge do adendo ("ementa aprovada pelo Rafael"), pelo motivo da ADR 0060: aprovar item por item não se sustenta, e um curso não põe nada na revisão.
6. **Foco por curso.** Um curso pode entrar no foco, ao lado das áreas. Valem os cards novos dos conceitos ligados a ele ou das áreas marcadas. Os vencidos não mudam.
7. **Fora deste corte:** importar plano de ensino em PDF (quando houver os planos), grade e semestres, prazos e notas, política de avaliação, leitura de artigos (F7).

## Entregas, nesta ordem
1. Curso e módulo na PWA, com o nível-alvo.
2. Ferramentas do MCP e materiais.
3. Ligação entre módulo e conceito, e foco por curso.

Sem data: começa quando o Rafael pedir.

## Consequências
- Mudam o `.importlinter`, o teste sentinela, o CLAUDE.md, o mapa de contextos e o glossário. Aceitar esta ADR autoriza essas mudanças, só para incluir o Currículo.
- Migração com um esquema novo (`curriculo`).
- Os 281 cards de Estrutura de Dados continuam no Arquivo (ADR 0045): vieram das ementas, e só voltam se ele pedir.

## Alternativas descartadas
- Usar só a área como disciplina: não tem módulo, material nem nível-alvo.
- Esperar a grade para começar o modelo: o estudo por conta própria não depende dela.
- Começar pelo PDF: não há planos de ensino, e o material da Estácio não é a fonte principal dele.
