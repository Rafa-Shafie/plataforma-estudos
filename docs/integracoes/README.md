# Integrações: o Sabiá no seu ecossistema

Situação em 11/12/2026. Resposta ao pedido de 10/12 sobre Dot, Duet, Claude Code, Segundo Cérebro e saúde.

- Para entregar ao Dot (ou a outro assistente): [assistentes.md](assistentes.md).
- Para montar o Atalho de saúde no iPhone: [saude-atalhos.md](saude-atalhos.md).
- A decisão de fronteira do Sabiá: [ADR 0044](../adr/0044-o-sabia-no-ecossistema.md).

## O que entendi

- Cada ferramenta tem uma responsabilidade e consulta a fonte das outras, sem copiar agenda, e-mail, conhecimento ou relatórios.
- **Dot** cuida da sua rotina. **Duet** coordena projetos de software. **Claude Code** implementa. **Codex** revisa.
- **Sabiá** é a fonte do aprendizado. **Segundo Cérebro** é o que você quer guardar e consultar.
- Planejado não é feito, e falta de registro não é falha.
- Nada do BTG entra em projeto pessoal.

## (a) Inventário

| Peça | Funciona | Falta | Depende de você |
|---|---|---|---|
| Sabiá, no código | despejo, propostas, aprovação automática (desligada de fábrica), suspender e corrigir, leitura de revisões, histórico, resumo e despejos | nada do P0 | |
| Sabiá, no ar | a versão anterior: só as 4 ferramentas antigas | atualizar; instalar os serviços (hoje o app depende de uma sessão do Claude Code aberta) | sim (ver o fim) |
| Dot | você já usa o MCP do Sabiá no ChatGPT | confirmar que o **Dot** enxerga o conector, inclusive em tarefa agendada | testar |
| Rotinas das 8h, 21h30 e domingo | desenhadas por você | criar no Dot | criar |
| Calendar e Gmail | você já usa no ChatGPT | confirmar no Dot | testar |
| Duet | saiu da prévia em 10/12 | decidir o fluxo de projetos | conversar comigo |
| GitHub | plataforma, vault e portfolio estão lá; o código do Segundo Cérebro não tem repositório remoto | Issues como lista única | decidir |
| Segundo Cérebro | vault com `inbox/` e processamento em lote; código na fase 2, fatia 1 | MCP (é do roteiro dele) | |
| Agent (candidaturas) e Cifra | | não encontrei o código neste computador | dizer onde estão, quando importar |
| WhatsApp | | nenhuma integração | |
| Saúde | contrato e dados de teste definidos | Atalho e destino | testar no iPhone |

### Limites do Sabiá que mudam o que os assistentes podem prometer

- Ele **não sabe se um card está certo**. As conferências olham forma e repetição. Um erro do assistente pode ser estudado até você tocar em "Está errado".
- A repetição é conferida por palavras parecidas, não por sentido.
- Ele **não reconhece enunciado de prova nem dado pessoal** num texto. Essa regra está nas instruções do MCP e depende do assistente.
- Ele não mede **duração** de estudo e ainda não calcula **domínio** nem retenção (F3). Os resumos são contagens.
- Ele roda no seu notebook: desligado ou sem internet, os assistentes não leem nada.
- Continuam valendo 10 cards novos por dia. Na última consulta havia 266 esperando: aprovados todos, apareceriam ao longo de cerca de 27 dias.

## (b) Plano por etapas

| Etapa | O que muda | Onde | Custo e risco |
|---|---|---|---|
| 0. Pôr no ar | versão nova e serviços do Windows | notebook (`scripts/atualizar.py`, `scripts/windows/instalar.cmd`) | duas colunas e tabelas novas no banco, com cópia antes |
| 1. Ligar | um toque em "Aprovação automática"; conectar o Dot; criar as três rotinas | PWA e Dot | um card errado pode entrar |
| 2. Rotina adaptativa | o Dot registra planejado × feito numa planilha privada sua; duas semanas só observando | Dot, Calendar, MCP do Sabiá. **Sem código novo** | o Dot precisa escrever em planilha; se não puder, começa só pelo resumo semanal |
| 3. Saúde | validar passos e sono com o Atalho; depois o resto | iPhone e uma pasta privada. **Fora do Sabiá** | o iOS pode não salvar no Drive sozinho nem ler o Saúde bloqueado |
| 4. Projetos | piloto com 3 a 5 Issues no GitHub; capturas do Segundo Cérebro por um documento | GitHub, Duet, Drive | o Duet divide o limite de uso com o Claude Code |
| 5. Cifra e WhatsApp | nada agora | | |

### Duet e GitHub

Pelo que verifiquei em 10/12, o Duet saiu da prévia ([SiliconANGLE](https://siliconangle.com/2026/12/10/anthropics-claude-duet-ai-agent-for-work-leaves-research-preview-and-drops-its-waitlist/)), usa os conectores da sua conta Claude, abre sessões do Claude Code e divide o mesmo limite de uso. Não há acesso dele ao Dot, nem preciso presumir que haja.

Proposta, para discutirmos:

- **Uma lista só:** GitHub Issues nos repositórios que já existem. Nada fica só na memória de um assistente.
- **Papéis:** o Duet prioriza e aponta bloqueios; o Claude Code implementa; o Codex revisa; o Dot lê o resumo semanal e não gerencia as Issues.
- **Uma tarefa, um dono:** cada Issue diz o agente responsável, o critério de aceite, o link da branch ou PR e o estado dos testes. Dois agentes não mexem na mesma alteração.
- **Concluída** é Issue fechada por PR integrada, não a existência de um commit.
- **Piloto:** 3 a 5 Issues antes de automatizar qualquer coisa.

### Segundo Cérebro

Não criei o MCP. O roteiro do projeto o prevê para uma fase adiante, com o objetivo de **você** aprender a construí-lo, e as regras de lá reservam a você as funções puras e os commits.

Enquanto isso, sem código: o Dot anota num documento privado "Capturas para o Segundo Cérebro" (data; se é fonte externa, reflexão sua ou conclusão; título; URL ou DOI), sem repetir URL, DOI ou título. No processamento semanal do `inbox/`, que você já definiu, o documento entra junto. O Dot não precisa escrever no vault.

O Sabiá guarda o que você deve saber **recuperar**; o Segundo Cérebro, o que quer **consultar**. Um não copia o outro.

### WhatsApp e Cifra

Não há conexão e não investiguei a fundo. Até onde sei, não existe forma oficial de um programa ler as conversas de uma conta pessoal, e as bibliotecas não oficiais violam os termos e podem bloquear o número: não recomendo. Quando algo importar, encaminhe a mensagem ao Dot. Cifra fica para quando o projeto existir, só com leitura.

## (e) Só você pode fazer

1. **Atualizar o app no ar.** Feche o VS Code (isso desliga o servidor que a sessão ligou), abra o PowerShell e rode:

   ```powershell
   cd C:\Estudos\app
   .venv\Scripts\python.exe -X utf8 scripts\atualizar.py --ambiente C:\Estudos\config\ambiente.env
   ```

   Precisa terminar em "Atualizado". Se parar antes, me mande a última tela (sem o arquivo de configuração).
2. **Instalar os serviços:** dois cliques em `C:\Estudos\app\scripts\windows\instalar.cmd` e aceitar o pedido de administrador. O app passa a ligar sozinho. Depois, reinicie o notebook e abra o Sabiá no iPhone.
3. **Ligar a aprovação automática** na aba Aprovar, se quiser. A fila antiga não entra junto: ela tem um botão separado.
4. **Testar o Dot:** "use o conector do Sabiá e me diga o que tenho para revisar". Se funcionar, entregue a ele o [guia](assistentes.md) e peça as três rotinas.
5. **Saúde:** o teste de 5 minutos em [saude-atalhos.md](saude-atalhos.md#primeiro-teste).
6. **Duet:** quando quiser, conversamos sobre o piloto.
