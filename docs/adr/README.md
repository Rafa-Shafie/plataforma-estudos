# Registros de decisão de arquitetura (ADRs)

Cada ADR registra **uma** decisão que afeta o código: contexto, decisão, consequências. Origem: seção 0 do [briefing](../briefing.md).

- **Status:** `Proposta` (escrita pelo agente) → `Aceita` (o Rafael aprovou) → `Substituída por NNNN`. ADR aceita não é editada: cria-se outra que a substitui.
- **Numeração:** sequencial deste repositório. O briefing cita a "ADR 0007" do Segundo Cérebro; aqui ela é chamada de **SC-ADR 0007**.
- **Formato:** curto (Nygard): Contexto, Decisão, Consequências, Alternativas descartadas quando houver.

| Nº | Decisão | Status |
|---|---|---|
| [0001](0001-usuario-unico.md) | Ferramenta pessoal de usuário único | Aceita |
| [0002](0002-python-ponta-a-ponta.md) | Python ponta a ponta no back-end | Aceita |
| [0003](0003-monolito-modular-hexagonal.md) | Monólito modular, 4 contextos, núcleo hexagonal | Aceita |
| [0004](0004-arquitetura-garantida-por-ferramenta.md) | Arquitetura garantida por ferramenta no CI | Aceita |
| [0005](0005-integracao-entre-contextos.md) | Contextos só se integram por `contratos` e eventos | Aceita |
| [0006](0006-postgres-verdade-neo4j-projecao.md) | Postgres como verdade, Neo4j como projeção via outbox | Aceita |
| [0007](0007-algoritmos-atras-de-portas.md) | Algoritmos atrás de portas | Aceita |
| [0008](0008-llm-nunca-calcula.md) | LLM nunca calcula métrica, plano nem nota | Aceita |
| [0009](0009-metricas-de-recuperacao.md) | Métrica de recuperação; tempo estudado não é métrica | Aceita |
| [0010](0010-rest-e-mcp-mesmos-casos-de-uso.md) | REST e MCP são portas para os mesmos casos de uso | Aceita |
| [0011](0011-conceito-fino-e-area.md) | Conceito fino agrupado em área; nó fino nunca é apagado | Aceita |
| [0012](0012-estados-do-conceito-e-zoom.md) | Estados do conceito e zoom automático | Aceita |
| [0013](0013-divida-de-revisao.md) | Dívida de revisão: aquecimento, trava leve, orçamento, metas | Aceita |
| [0014](0014-politica-de-avaliacao.md) | Política de avaliação como estratégia por instituição | Aceita |
| [0015](0015-previsao-de-nota-em-faixa.md) | Previsão de nota em faixa, validada contra a nota real | Aceita |
| [0016](0016-hospedagem-opcao-a.md) | Hospedagem opção A com plano de saída | Aceita |
| [0017](0017-pwa-em-react-vite.md) | PWA em React + Vite | Aceita |
| [0018](0018-notas-de-revisao-e-limite-de-novos.md) | Notas de revisão (4) e limite de 10 cards novos por dia | Aceita |
| [0019](0019-origem-e-aprovacao-de-cards-e-conceitos.md) | Origem e aprovação de cards e conceitos propostos | Aceita |
| [0020](0020-vencimento-por-dia-como-no-anki.md) | Vencimento por dia, como no Anki | Aceita |
| [0021](0021-agendador-fsrs.md) | Agendador FSRS: configuração e dados guardados | Aceita |
| [0022](0022-persistencia-no-postgres.md) | Persistência no Postgres | Aceita |
| [0023](0023-api-rest.md) | API REST (FastAPI) | Aceita |
| [0024](0024-pwa-revisao-e-aprovacao.md) | PWA da F1: revisão e aprovação | Aceita |
| [0025](0025-conceito-e-cards-de-uma-vez.md) | Decidir sobre o conceito e os cards dele de uma vez | Aceita |
| [0026](0026-endereco-publico.md) | Endereço público: dois subdomínios de um domínio próprio | Aceita |
| [0027](0027-ferramentas-do-mcp-na-f1.md) | MCP da F1: quatro ferramentas, e o MCP nunca aprova | Aceita |
| [0028](0028-login-do-mcp-so-vale-para-o-mcp.md) | O login do MCP só vale para o MCP | Aceita |
| [0029](0029-despejo-na-ingestao.md) | Despejo: o primeiro caso de uso da Ingestão | Aceita |
| [0030](0030-card-novo-em-conceito-aprovado.md) | Card novo em conceito aprovado, pela PWA | Aceita |
| [0031](0031-corrigir-e-suspender-o-aprovado.md) | Corrigir e suspender o que já foi aprovado | Aceita |
| [0032](0032-previa-do-intervalo-e-desfazer.md) | Prévia do intervalo e desfazer a última resposta | Aceita |
| [0033](0033-situacao-estado-e-evidencia.md) | Situação, estado de revisão e nível de evidência | Aceita |
| [0034](0034-nivel-do-conceito.md) | Nível do conceito | Aceita |
| [0035](0035-area-continua-texto-ate-a-f3.md) | Área continua texto até a F3 | Aceita |
| [0036](0036-tipos-e-origens-de-card.md) | Tipos e origens de card entram quando forem usados | Aceita |
| [0037](0037-confianca-antes-de-revelar.md) | Confiança antes de revelar a resposta | Aceita |
| [0038](0038-evidencia-e-nomes-de-eventos.md) | Evidência genérica e nomes estáveis para os eventos | Aceita |
| [0039](0039-curriculo-quinto-contexto.md) | Currículo, o quinto contexto | Aceita |
| [0040](0040-conceito-repetido-no-despejo.md) | Conceito repetido num despejo é reaproveitado | Aceita |
| [0041](0041-pondo-no-ar-no-notebook.md) | Pôr no ar no notebook (fatia 7) | Aceita |
| [0042](0042-aprovacao-automatica-por-politica.md) | Aprovação automática de cards, por política que o Rafael liga | Aceita |
| [0043](0043-leitura-da-atividade-no-mcp.md) | O MCP também lê o que foi estudado | Aceita |
| [0044](0044-o-sabia-no-ecossistema.md) | O Sabiá no ecossistema: fornece evidência; rotina e saúde ficam fora | Aceita |
| [0045](0045-arquivo.md) | Arquivo: guardar o que não está sendo estudado | Aceita |
| [0046](0046-conferencia-por-um-segundo-modelo.md) | Conferência: um segundo modelo olha o card antes de ele entrar | Aceita |
| [0047](0047-fila-de-aprendizado.md) | Fila de aprendizado: o que falta estudar, separado do que se revisa | Aceita |
| [0048](0048-meta-de-cards-novos.md) | Os 10 cards novos viram meta, não teto | Aceita |
| [0049](0049-progresso-e-retrospectiva.md) | Aba Progresso e retrospectiva do ano | Aceita |
| [0050](0050-descartar-item-da-fila.md) | Descartar um item da fila de aprendizado, com volta | Aceita |
| [0051](0051-conteudo-da-retrospectiva.md) | O que a retrospectiva do ano mostra | Aceita |
| [0052](0052-como-o-desfazer-e-a-previa-funcionam.md) | Como o desfazer da última resposta e a prévia do intervalo funcionam | Aceita |
| [0053](0053-diario-de-duvidas.md) | Diário de dúvidas | Aceita |
| [0054](0054-caderno-de-erros.md) | Caderno de erros | Aceita |
| [0055](0055-lembrete-de-revisao.md) | Lembrete de revisão no iPhone | Aceita |
| [0056](0056-card-de-multipla-escolha-e-de-termo.md) | Card de múltipla escolha e card de termo | Aceita |
| [0057](0057-novo-visual-da-pwa.md) | Novo visual da PWA | Aceita |
| [0058](0058-escolha-de-tema.md) | Escolha entre modo claro e escuro | Aceita |
| [0059](0059-foco-por-area.md) | Foco: as áreas do momento vêm primeiro | Aceita |
| [0060](0060-aprovar-sem-cobranca.md) | O Rafael tira o que não quer, em vez de aprovar o que quer | Aceita |
| [0061](0061-primeiro-corte-do-curriculo.md) | Primeiro corte do Currículo: curso, módulo, material e foco por curso | Aceita |
| [0062](0062-primeiro-corte-do-grafo.md) | Primeiro corte do grafo: pré-requisitos, nível de evidência e aquecimento | Aceita |
| [0063](0063-tela-de-inicio.md) | Tela de início depois do login | Aceita |
| [0064](0064-espacos.md) | Espaços: estudos separados que não competem entre si | Aceita |
| [0065](0065-sabia-no-cloud-run.md) | O Sabiá sai do notebook e vai para o Google Cloud Run | Aceita |
| [0066](0066-contagem-por-dia-para-o-painel.md) | O Painel lê a contagem de revisões por dia | Aceita |
| [0068](0068-nao-dormir-na-bateria.md) | O notebook não dorme sozinho nem na bateria | Proposta |
| [0069](0069-conferencia-fora-do-notebook.md) | A conferência sai do notebook | Proposta |
