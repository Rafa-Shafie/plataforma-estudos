# 0064 — Espaços: estudos separados que não competem entre si

- **Status:** Aceita (2026-12-27) · **Data:** 2026-12-27 · **Origem:** conversa com o Rafael em 2026-12-27; muda, por espaço, a meta das ADRs 0018 e 0048, o foco das ADRs 0059 e 0061, o aquecimento da ADR 0062 e o texto do lembrete da ADR 0055

## Contexto
O Rafael vai estudar inglês no Sabiá, com o vocabulário das aulas que faz, e não quer que isso dispute lugar com tecnologia. Hoje há uma fila só, uma meta de 10 cards novos e um foco para o app inteiro. O foco não resolve: ele escolhe quais cards novos ocupam a mesma meta, e os vencidos aparecem todos juntos.

Depois podem vir espanhol, nutrição e musculação, ou a divisão de tecnologia em partes (fundamentos de computação, IA). A solução não pode ser feita só para idiomas nem ter uma lista fixa.

## Decisão

### O que é um espaço
1. **Espaço** é um conjunto de áreas que o Rafael estuda à parte, com fila, meta e foco próprios. Os espaços são dados: ele cria, renomeia e ordena quantos quiser, na PWA. Nenhum nome de espaço fica no código.
2. **Cada área pertence a um espaço só**, e o conceito segue a sua área. O espaço não é um campo do conceito nem do card.
3. **Há um espaço padrão.** Ele recebe a área que ainda não tem espaço e o conceito sem área. Começa com o nome "Tecnologia" e com tudo o que existe hoje.
4. **Criar um espaço já reserva para ele a área de mesmo nome.** Assim, o que chegar do assistente com a área "Inglês" vai para o espaço Inglês. Maiúscula, acento e espaço sobrando não contam.
5. **Mover uma área para outro espaço** leva os conceitos e os cards dela, sem mudar agenda nem histórico. É assim que um espaço se divide em dois.
6. **Só se tira um espaço vazio**, e nunca o padrão. Nada é apagado: antes, as áreas vão para outro.

### Revisão
7. **A sessão é de um espaço.** Vencidos, novos, "Continuar com cards novos" e aquecimento vêm só dele. Não há sessão com tudo junto.
8. **Cada espaço tem a sua meta de cards novos por dia**, que o Rafael muda na PWA. Tecnologia fica com 10 e Inglês começa com 5. Meta zero pausa os novos; os vencidos continuam. Ao mudar uma meta, a tela mostra a soma de todos os espaços.
9. **Foco por espaço.** As marcas de hoje continuam. Marcar uma área só afeta os novos do espaço dela, e de um curso em foco valem os conceitos que estão no espaço aberto. É assim que ele cobra mais umas áreas do que outras.
10. **Pré-requisito pode ligar conceitos de espaços diferentes.** O aviso da trava leve aparece mesmo assim; o card de aquecimento, não. O limite de 5 por dia passa a ser de cada espaço.

### Telas, lembrete e assistente
11. **Um seletor no topo escolhe o espaço**, e as cinco abas continuam as mesmas. O aparelho lembra o último escolhido. O seletor mostra o que espera em cada espaço, para nada ficar escondido.
12. **O lembrete continua um só por dia**, com a quantidade de cada espaço ("8 em Tecnologia, 4 em Inglês"). Nunca o conteúdo de um card.
13. **O assistente não cria, não move e não muda espaço nem meta.** As consultas dele passam a dizer o espaço. Ao propor conceito numa área nova, ele pode indicar um espaço que já existe; sem indicação, vale o padrão.

### Onde mora
14. O espaço e as áreas dele são do **Conhecimento**, publicados em `contratos`. A meta e o foco são da **Prática**. A área continua texto (ADR 0035).

## Entregas, nesta ordem
1. **Separar a revisão:** criar espaço, mover área, seletor, sessão, meta e foco por espaço, em Revisar, Conceitos e Aprovar. O lembrete e a consulta de revisões do MCP já somam certo. Com isto o inglês pode começar.
2. **Separar o que se mede e o que se avisa:** Progresso, caderno de erros, retrospectiva, texto do lembrete e consultas do MCP.
3. **Separar o Aprender:** fila de aprendizado, cursos e dúvidas. Até lá, essa aba mostra tudo, em qualquer espaço.

## Fora desta decisão
- **Cobrar mais uma área por peso ou porcentagem.** Meta e foco por espaço são o primeiro passo; a prioridade calculada continua na F5.
- **Card de áudio, frase com lacuna e nível de idioma (A1 a C2).** Só se o uso do inglês pedir, com ADR própria.
- **Mais de um usuário.** A ADR 0001 continua valendo. Os espaços não preparam contas nem login; só evitam prender o Sabiá aos assuntos de hoje.
- **Dado de saúde.** Um espaço de nutrição ou musculação guarda conceitos para estudar. Peso, dieta, treino feito e exame continuam fora (ADR 0044).

## Consequências
- Os espaços não competem pela meta, mas o tempo do Rafael é um só: cada espaço soma cards novos e as revisões deles.
- Os cards de um espaço que ele não abre vencem sem aparecer na sessão dos outros. O seletor e o lembrete são o que o avisa.
- Uma área escrita de outro jeito ("English") cai no padrão até ele movê-la.
- A mesma área não fica em dois espaços. Se um assunto servir a dois, ele escolhe um e usa pré-requisito para ligar.
- Mover uma área muda também a contagem do dia: os novos já respondidos contam no espaço em que a área está agora.
- A meta sai da configuração (`ESTUDOS_LIMITE_DE_NOVOS`) e vai para o banco. O valor atual vira a meta do espaço padrão.
- Migrações nos esquemas `conhecimento` e `pratica`, e repositório novo no teste de contrato. "Espaço" e "Espaço padrão" entram no glossário antes do código.

## Alternativas descartadas
- **Uma aba para cada assunto:** a barra já tem cinco abas, e elas dizem o que fazer, não sobre o quê.
- **Só usar o foco:** a meta e os vencidos continuariam misturados.
- **"Estudos, Inglês e Espanhol" fixos no código:** cada assunto novo pediria programação.
- **O espaço como campo do conceito:** permitiria a mesma área em dois espaços e exigiria marcar conceito por conceito.
- **Uma instalação do Sabiá para cada assunto:** separa tudo, mas dobra banco, endereço, cópia e conector, e impede ligar conceitos entre eles.
