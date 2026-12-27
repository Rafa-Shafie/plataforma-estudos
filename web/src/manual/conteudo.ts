// O texto do manual. As ferramentas são conferidas contra docs/api/mcp.json (que o servidor
// gera): ferramenta nova sem entrada aqui, ou entrada de ferramenta que sumiu, quebra o teste.

export interface Ferramenta {
  nome: string;
  titulo: string;
  /** Frases que dá para dizer ao ChatGPT ou ao Claude. */
  peca: string[];
  acontece: string;
}

export const GRUPOS_DE_FERRAMENTAS: { titulo: string; ferramentas: Ferramenta[] }[] = [
  {
    titulo: "Guardar o que você estudou",
    ferramentas: [
      {
        nome: "registrar_despejo",
        titulo: "Contar uma aula",
        peca: [
          "Vou contar o que lembro da aula de hoje; registre no Sabiá.",
          "Terminei este módulo. Anote o que eu explicar e proponha os cards.",
        ],
        acontece:
          "Guarda o que você escreveu e propõe conceitos e cards. Eles esperam na aba Aprovar, a não ser que a aprovação automática esteja ligada.",
      },
      {
        nome: "propor_cards",
        titulo: "Pedir mais cards de um conceito",
        peca: [
          "Faça mais três cards sobre idempotência no Sabiá.",
          "Faça uma questão de múltipla escolha sobre heap, escrita por você.",
          "Crie um card de termo para idempotência.",
        ],
        acontece:
          "Propõe cards para um conceito que já existe, sem repetir as perguntas. Pode ser pergunta e resposta, múltipla escolha (de 3 a 5 alternativas, nunca copiada de lista, simulado ou prova) ou termo (o que é, como funciona e onde aparece).",
      },
      {
        nome: "consultar_conceitos",
        titulo: "Ver o que já existe",
        peca: ["O que eu já tenho no Sabiá sobre filas?"],
        acontece: "Lista os conceitos e as perguntas dos cards, sem as respostas. Só lê.",
      },
      {
        nome: "listar_propostas",
        titulo: "Ver o que espera a sua aprovação",
        peca: ["O que está esperando eu aprovar no Sabiá?"],
        acontece: "Mostra as propostas e por que cada uma ficou retida. Aprovar é só no app.",
      },
    ],
  },
  {
    titulo: "O que ainda falta estudar",
    ferramentas: [
      {
        nome: "registrar_na_fila_de_aprendizado",
        titulo: "Anotar um assunto para estudar",
        peca: ["Não sei o que é webhook. Coloque na minha fila de aprendizado."],
        acontece:
          "Entra em Aprender → Para estudar, com o porquê e a origem. Não cria conceito nem card.",
      },
      {
        nome: "consultar_fila_de_aprendizado",
        titulo: "Ver a fila",
        peca: ["O que devo estudar primeiro, pela minha fila?"],
        acontece: "Lê a fila, na ordem de prioridade e andamento. Só lê.",
      },
    ],
  },
  {
    titulo: "Dúvidas",
    ferramentas: [
      {
        nome: "registrar_duvida",
        titulo: "Anotar uma dúvida",
        peca: ["Fiquei com a dúvida: por que o webhook pode chegar duas vezes? Anote no Sabiá."],
        acontece: "Entra em Aprender → Dúvidas, aberta. Só você resolve ou descarta, no app.",
      },
      {
        nome: "consultar_duvidas",
        titulo: "Rever as dúvidas",
        peca: ["Quais dúvidas minhas estão abertas?"],
        acontece: "Lê as abertas e as resolvidas, com o que você escreveu. Só lê.",
      },
    ],
  },
  {
    titulo: "Cursos",
    ferramentas: [
      {
        nome: "registrar_curso",
        titulo: "Montar um curso",
        peca: [
          "Monte no Sabiá um curso de Redes, meu, com os módulos em ordem e materiais para cada um.",
        ],
        acontece:
          "Entra direto em Aprender → Cursos. Só acrescenta: não muda nem apaga, e o que você removeu não volta. Não cria conceito nem card. Confira os links.",
      },
      {
        nome: "consultar_cursos",
        titulo: "Ver os cursos",
        peca: ["Quais cursos tenho no Sabiá, e com que materiais?"],
        acontece: "Lê os cursos, os módulos e os materiais. Só lê.",
      },
    ],
  },
  {
    titulo: "Pré-requisitos",
    ferramentas: [
      {
        nome: "registrar_prerequisitos",
        titulo: "Ligar pré-requisitos",
        peca: ["Ligue os pré-requisitos entre os meus conceitos de grafos."],
        acontece:
          "Entra direto e aparece na página de cada conceito. O que você tirou não volta. Não cria conceito nem card.",
      },
      {
        nome: "consultar_prerequisitos",
        titulo: "Ver os pré-requisitos",
        peca: ["Do que preciso antes de estudar AVL, segundo o Sabiá?"],
        acontece: "Lê o que está ligado e o que você tirou. Só lê.",
      },
    ],
  },
  {
    titulo: "Listas, simulados e provas",
    ferramentas: [
      {
        nome: "registrar_tentativa",
        titulo: "Registrar um resultado",
        peca: [
          "Aqui está o gabarito da Lista 2 de redes e o que marquei. Registre no Sabiá.",
          "Fiz o simulado: errei a 3 e a 7. Registre os resultados.",
        ],
        acontece:
          "Guarda, por questão, o conceito, se você acertou e o tipo do erro. O enunciado não é guardado. Nada conta até você confirmar na aba Aprovar.",
      },
      {
        nome: "consultar_tentativas",
        titulo: "Rever o caderno de erros",
        peca: ["O que errei no último simulado?"],
        acontece: "Lê os resultados confirmados e os que esperam você. Só lê.",
      },
    ],
  },
  {
    titulo: "Acompanhar o estudo",
    ferramentas: [
      {
        nome: "consultar_revisoes",
        titulo: "O que há para revisar",
        peca: ["O que tenho para revisar hoje?"],
        acontece: "Conta os vencidos, os novos de hoje e o que está agendado. Só lê.",
      },
      {
        nome: "resumo_de_estudo",
        titulo: "Resumo de um período",
        peca: ["Como foi minha semana no Sabiá?"],
        acontece: "Revisões por dia, nota e área, e onde você mais errou. Só lê.",
      },
      {
        nome: "consultar_historico",
        titulo: "Revisão por revisão",
        peca: ["Eu revisei ontem? Quantos cards?"],
        acontece: "Lista as revisões de um período, com data e hora. Só lê.",
      },
      {
        nome: "consultar_despejos",
        titulo: "Quando você contou o que estudou",
        peca: ["Quando foi meu último despejo?"],
        acontece: "Lista os despejos de um período, sem o texto. Só lê.",
      },
    ],
  },
];

/** Igual ao texto de docs/integracoes/assistentes.md (um teste confere). */
export const TEXTO_DAS_INSTRUCOES =
  "Você tem o conector do Sabiá. Quando aparecer, neste trabalho, um conceito técnico que eu preciso aprender e ainda não estudei, consulte a fila de aprendizado e registre lá (sem criar card), com a origem, o porquê em uma frase e a prioridade que você sugere. Me diga em uma linha o que registrou. Se eu disser que fiquei com uma dúvida, anote com `registrar_duvida`. Se eu mandar o resultado de uma lista, simulado ou prova, registre com `registrar_tentativa`, sem o enunciado. Só proponha card do que eu disser que já estudei. Nunca escreva no Sabiá nome de empresa ou cliente, dado interno ou dado pessoal.";

export const NUNCA = [
  "Responder um card por você.",
  "Aprovar, editar ou suspender cards.",
  "Mudar quando um card volta, ou ligar a aprovação automática.",
  "Resolver ou descartar uma dúvida, ou mudar a prioridade de um item da fila.",
  "Confirmar o resultado de uma lista ou simulado.",
  "Mostrar o verso de um card numa consulta do que há para revisar.",
];

export const TELAS: { nome: string; faz: string[] }[] = [
  {
    nome: "Espaços",
    faz: [
      "Um espaço junta áreas que você estuda à parte, como Inglês. Tem fila, meta de cards novos e foco próprios: um não aparece nem gasta a meta do outro.",
      "O botão no alto de Revisar, Conceitos e Aprovar troca de espaço e mostra o que espera em cada um. O aparelho lembra o último.",
      "Em “Gerenciar espaços” você cria, renomeia, muda a ordem e a meta (zero pausa os cards novos) e move áreas. Mover não muda a agenda dos cards.",
      "Um espaço novo já fica com a área de mesmo nome. Área sem espaço vai para o espaço padrão, que não sai.",
      "Aprender e Progresso ainda mostram tudo junto.",
    ],
  },
  {
    nome: "Revisar",
    faz: [
      "Antes de ver a resposta, marque a confiança (opcional); depois dê a nota. Cada botão diz em quanto tempo o card volta.",
      "Desfazer anula a última resposta.",
      "Aquecimento: antes da fila, até 5 cards por dia de pré-requisitos do que você vai revisar. Vale como revisão e dá para pular.",
      "Se um pré-requisito nunca foi testado ou você errou na última vez, o card avisa com o nome. Nada é bloqueado.",
      "Múltipla escolha: toque numa alternativa para ver a resposta; o app sugere “Errei” se você errou ou pulou, mas a nota é sua. Termo: explique com as suas palavras e depois veja as três camadas.",
      "“Está errado” tira o card da revisão sem apagar.",
      "“Não quero este assunto” tira da revisão todos os cards do conceito; dá para trazer de volta em Conceitos.",
      "Cumprida a meta de cards novos do dia, dá para continuar.",
      "No teclado: espaço mostra a resposta, 1 a 4 dão a nota, Z desfaz.",
      "Lembrete (no alto da tela): um aviso por dia no iPhone, na hora que escolher, só se houver card. Ligue pelo app aberto pelo ícone da tela de início.",
    ],
  },
  {
    nome: "Aprender",
    faz: [
      "Para estudar: o que falta aprender. Você muda prioridade e andamento, ou descarta (dá para restaurar).",
      "Dúvidas: anote, resolva escrevendo o que entendeu, reabra ou descarte.",
      "Cursos: cadastre disciplinas e cursos, com o nível que quer alcançar, os módulos em ordem e os materiais de cada um. Em cada módulo, “+ Conceitos” liga o que ele cobre; “Focar” no curso faz os cards novos virem desses conceitos (e das áreas em foco). Não cria conceito nem card. O que você remover pode voltar.",
    ],
  },
  {
    nome: "Conceitos",
    faz: [
      "Busque um conceito aprovado, veja os cards dele e crie um card novo.",
      "“Focar” numa área faz os cards novos virem só das áreas em foco. Os que você já começou continuam voltando, de qualquer área.",
      "Na página do conceito, tire o assunto inteiro da revisão ou traga de volta.",
      "Ainda na página, “Pré-requisitos” mostra do que o conceito precisa e para o que é base. Você liga, tira e devolve; isso não mexe em card nem em agenda.",
      "Cada ligação mostra quanto há de evidência: não testado, pouca evidência ou estimativa firme (5 respostas em 2 dias). Não é quanto você sabe.",
    ],
  },
  {
    nome: "Aprovar",
    faz: [
      "Aprove, edite ou descarte o que foi proposto; “Novo conceito” cria um à mão.",
      "Aprovação automática: o que passa nas conferências entra sozinho (desligada de fábrica). O resto fica em “Ficaram de fora” e não cobra você.",
      "Resultados de listas e simulados: corrija se preciso e confirme.",
      "Fora da revisão: corrija e devolva um card suspenso.",
      "Arquivo: guarde áreas que não está estudando e traga de volta quando quiser.",
    ],
  },
  {
    nome: "Progresso",
    faz: [
      "Quanto você respondeu e o acerto por área, conceito e confiança.",
      "Pré-requisitos com dificuldade: os que tiveram “errei” ou “difícil” nos últimos 30 dias.",
      "Erros: padrões, tipos de erro e conceitos em que mais erra, nos últimos 90 dias.",
      "De 15/12 a 15/01, a retrospectiva do ano.",
    ],
  },
];
