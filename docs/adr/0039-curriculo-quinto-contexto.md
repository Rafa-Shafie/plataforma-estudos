# 0039 — Currículo, o quinto contexto

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 2 (item 8); ADR 0003, ADR 0005 e ADR 0014

## Contexto
Cursos (da faculdade, autorais e externos), tema e módulo, ementa, nível-alvo, grade e semestres precisam de um dono. Hoje o mapa põe curso, material e ementa na Ingestão.

## Decisão (o pacote nasce na F3a)
- Novo contexto **Currículo**: cursos e a estrutura deles, ementa, nível-alvo, grade e semestres, prazos e notas obtidas, modo "só acompanhar", projetos e artigos como fontes, e a ligação entre módulo e conceito.
- **Conhecimento** diz o que existe e como se liga; **Currículo** diz onde e quando se estuda. A **Ingestão** fica só com processos.
- A política de avaliação continua sendo uma estratégia na Avaliação (ADR 0014); o curso diz qual usar.
- A grade é a ordem padrão, nunca uma trava.

## Consequências
- Na F3a mudam o `.importlinter`, o teste sentinela, o CLAUDE.md e o mapa, com a aprovação do Rafael.
- "Curso", "Disciplina", "Material" e "Ementa" passam da Ingestão para o Currículo.

## Alternativas descartadas
Pôr o currículo dentro de Conhecimento: misturaria o que existe com onde foi ensinado, e o contexto passaria a mudar por dois motivos diferentes.
