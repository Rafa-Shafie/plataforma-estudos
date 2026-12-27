// O cliente da API. Os tipos vêm de esquema.d.ts, gerado do OpenAPI do servidor (ADR 0024):
// se a API mudar e o front não acompanhar, o `tsc` reclama.
import createClient from "openapi-fetch";

import type { components, paths } from "./esquema";

export type Sessao = components["schemas"]["SessaoOut"];
export type Conceito = components["schemas"]["ConceitoOut"];
export type CardsPorConceito = components["schemas"]["CardsPorConceitoOut"];
export type CardsDoConceito = components["schemas"]["CardsDoConceitoOut"];
export type CardDoConceito = components["schemas"]["CardDoConceitoOut"];
export type TipoDeCard = components["schemas"]["TipoDeCard"];
export type DetalhesDoCard = components["schemas"]["DetalhesDoCard"];
export type CardParaRevisar = components["schemas"]["CardParaRevisarOut"];
export type Nota = components["schemas"]["Nota"];
export type Confianca = components["schemas"]["Confianca"];
export type Resposta = components["schemas"]["RespostaOut"];
export type Previa = components["schemas"]["PreviaOut"];
export type PropostasDoConceito = components["schemas"]["PropostasDoConceitoOut"];
export type CardDaProposta = components["schemas"]["CardDaPropostaOut"];
export type PropostaNova = components["schemas"]["PropostaNovaIn"];
export type NivelDoConceito = components["schemas"]["NivelDoConceito"];
export type CardSuspenso = components["schemas"]["CardSuspensoOut"];
export type Automacao = components["schemas"]["AutomacaoOut"];
export type Arquivo = components["schemas"]["ArquivoOut"];
export type CardsDaArea = components["schemas"]["CardsDaAreaOut"];
export type EntradaAutomatica = components["schemas"]["EntradaAutomaticaOut"];
export type ItemDaFila = components["schemas"]["ItemDaFilaOut"];
export type MudancaNaFila = components["schemas"]["MudancaNaFilaIn"];
export type Andamento = components["schemas"]["Andamento"];
export type Prioridade = components["schemas"]["Prioridade"];
export type TipoDeOrigem = components["schemas"]["TipoDeOrigem"];
export type Progresso = components["schemas"]["ProgressoOut"];
export type EvidenciaDoConceito = components["schemas"]["EvidenciaDoConceitoOut"];
export type PrerequisitoComDificuldade = components["schemas"]["PrerequisitoComDificuldadeOut"];
export type Recorte = components["schemas"]["Recorte"];
export type Aproveitamento = components["schemas"]["AproveitamentoOut"];
export type Faixa = components["schemas"]["Faixa"];
export type Enganos = components["schemas"]["EnganosOut"];
export type Retrospectiva = components["schemas"]["RetrospectivaOut"];
export type AreaMedida = components["schemas"]["AreaOut"];
export type PrerequisitosDoConceito = components["schemas"]["PrerequisitosDoConceitoOut"];
export type ConceitoLigado = components["schemas"]["ConceitoLigadoOut"];
export type Curso = components["schemas"]["CursoOut"];
export type Modulo = components["schemas"]["ModuloOut"];
export type DadosDoCurso = components["schemas"]["CursoIn"];
export type OrigemDoCurso = components["schemas"]["OrigemDoCurso"];
export type Material = components["schemas"]["MaterialOut"];
export type DadosDoMaterial = components["schemas"]["MaterialIn"];
export type TipoDeMaterial = components["schemas"]["TipoDeMaterial"];
export type Foco = components["schemas"]["FocoOut"];
export type EspacoComAreas = components["schemas"]["EspacoOut"];
export type RevisaoDoEspaco = components["schemas"]["RevisaoDoEspacoOut"];
export type Duvida = components["schemas"]["DuvidaOut"];
export type Tentativa = components["schemas"]["TentativaOut"];
export type CorrecaoDeTentativa = components["schemas"]["CorrecaoDeTentativaIn"];
export type Fonte = components["schemas"]["Fonte"];
export type TipoDeErro = components["schemas"]["TipoDeErro"];
export type CadernoDeErros = components["schemas"]["CadernoDeErrosOut"];
export type DuvidaRegistrada = components["schemas"]["DuvidaRegistradaOut"];
export type EstadoDoLembrete = components["schemas"]["LembreteOut"];
export type AparelhoDoLembrete = components["schemas"]["AparelhoIn"];

/** Uma falha que dá para mostrar ao Rafael como está. */
export class ErroDaApi extends Error {
  readonly status: number | undefined;

  constructor(mensagem: string, status?: number) {
    super(mensagem);
    this.name = "ErroDaApi";
    this.status = status;
  }
}

/** O que a tela de revisão precisa do servidor. Os testes usam uma versão falsa. */
export interface ApiDeRevisao {
  /**
   * `continuar`: cumprida a meta, traz mais um card novo (ADR 0048). Sem `espacoId`, vem a
   * sessão do espaço padrão (ADR 0064).
   */
  buscarSessao(continuar?: boolean, espacoId?: string): Promise<Sessao>;
  /** `confianca` é a marcada antes de revelar; fica de fora se ele pulou (ADR 0037). */
  responder(
    cardId: string,
    nota: Nota,
    confianca?: Confianca,
    aquecimento?: boolean,
  ): Promise<Resposta>;
  /** Tira o card da revisão sem apagar nada (ADR 0031). */
  suspenderCard(cardId: string): Promise<void>;
  /** "Não quero este assunto": suspende todos os cards ativos do conceito (ADR 0060). */
  suspenderConceito(conceitoId: string): Promise<void>;
  /** Desfaz a última resposta: o card volta como estava, e a revisão fica anulada (ADR 0032). */
  desfazerResposta(revisaoId: string): Promise<void>;
}

/** O que a tela de aprovação precisa do servidor (ADR 0024 e ADR 0025). */
export interface ApiDeAprovacao {
  listarPropostas(): Promise<PropostasDoConceito[]>;
  proporConceitoComCards(proposta: PropostaNova): Promise<void>;
  editarConceito(
    conceitoId: string,
    nome: string,
    area: string | null,
    nivel: NivelDoConceito | null,
  ): Promise<void>;
  /** Sem `detalhes`, os campos do tipo (alternativas, camadas) ficam como estão (ADR 0056). */
  editarCard(
    cardId: string,
    frente: string,
    verso: string,
    detalhes?: DetalhesDoCard,
  ): Promise<void>;
  aprovarConceito(conceitoId: string): Promise<void>;
  aprovarConceitoComCards(conceitoId: string): Promise<void>;
  descartarConceito(conceitoId: string): Promise<void>;
  aprovarCard(cardId: string): Promise<void>;
  descartarCard(cardId: string): Promise<void>;
  listarSuspensos(): Promise<CardSuspenso[]>;
  corrigirCard(
    cardId: string,
    frente: string,
    verso: string,
    tratarComoNovo: boolean,
    detalhes?: DetalhesDoCard,
  ): Promise<void>;
  reativarCard(cardId: string): Promise<void>;
  suspenderCard(cardId: string): Promise<void>;
  buscarAutomacao(): Promise<Automacao>;
  /** Sem `conferencia`, o segundo interruptor fica como está (ADR 0046). */
  mudarAutomacao(ligada: boolean, conferencia?: boolean): Promise<void>;
  aprovarTudo(conceitoIds: string[], cardIds: string[]): Promise<void>;
  desfazerLote(): Promise<void>;
  buscarArquivo(): Promise<Arquivo>;
  arquivarAreas(areas: (string | null)[]): Promise<void>;
  trazerDeVolta(areas: (string | null)[]): Promise<void>;
}

/** Os espaços: áreas estudadas à parte, com fila e meta próprias (ADR 0064). */
export interface ApiDeEspacos {
  /** Na ordem do Rafael, com as áreas que têm conceito. */
  buscarEspacos(): Promise<EspacoComAreas[]>;
  /** A meta de cada um e quantos cards a sessão dele traria agora. */
  buscarRevisaoDosEspacos(): Promise<RevisaoDoEspaco[]>;
  /** O espaço novo já fica com a área de mesmo nome. */
  criarEspaco(nome: string): Promise<void>;
  renomearEspaco(espacoId: string, nome: string): Promise<void>;
  /** Todos os espaços, na nova ordem. */
  ordenarEspacos(espacoIds: string[]): Promise<void>;
  /** Só sai um espaço vazio, e nunca o padrão. */
  tirarEspaco(espacoId: string): Promise<void>;
  /** Leva junto os conceitos e os cards da área. */
  moverArea(area: string, espacoId: string): Promise<void>;
  mudarMetaDoEspaco(espacoId: string, meta: number): Promise<void>;
}

/** O que falta estudar (ADR 0047). Nada aqui cria conceito nem card. */
export interface ApiDaFila {
  buscarFila(): Promise<ItemDaFila[]>;
  mudarItemDaFila(itemId: string, mudanca: MudancaNaFila): Promise<void>;
  /** Sai da fila e fica no histórico (ADR 0050). */
  descartarItemDaFila(itemId: string): Promise<void>;
  restaurarItemDaFila(itemId: string): Promise<void>;
}

/** Curso e módulo (ADR 0061). Nada aqui cria conceito nem card. */
export interface ApiDeCursos {
  /** Inclusive os removidos. */
  buscarCursos(): Promise<Curso[]>;
  criarCurso(dados: DadosDoCurso): Promise<void>;
  editarCurso(cursoId: string, dados: DadosDoCurso): Promise<void>;
  removerCurso(cursoId: string): Promise<void>;
  restaurarCurso(cursoId: string): Promise<void>;
  adicionarModulo(cursoId: string, nome: string): Promise<void>;
  renomearModulo(cursoId: string, moduloId: string, nome: string): Promise<void>;
  removerModulo(cursoId: string, moduloId: string): Promise<void>;
  restaurarModulo(cursoId: string, moduloId: string): Promise<void>;
  adicionarMaterial(cursoId: string, moduloId: string, dados: DadosDoMaterial): Promise<void>;
  editarMaterial(
    cursoId: string,
    moduloId: string,
    materialId: string,
    dados: DadosDoMaterial,
  ): Promise<void>;
  removerMaterial(cursoId: string, moduloId: string, materialId: string): Promise<void>;
  restaurarMaterial(cursoId: string, moduloId: string, materialId: string): Promise<void>;
  /** Os conceitos do módulo passam a ser exatamente estes. */
  ligarConceitos(cursoId: string, moduloId: string, conceitoIds: string[]): Promise<void>;
}

/** O diário de dúvidas (ADR 0053). Nada aqui vira card. */
export interface ApiDeDuvidas {
  buscarDuvidas(): Promise<Duvida[]>;
  anotarDuvida(pergunta: string, conceitoId: string | null): Promise<DuvidaRegistrada>;
  /** `entendimento` é opcional: em branco, só marca como resolvida. */
  resolverDuvida(duvidaId: string, entendimento: string): Promise<void>;
  reabrirDuvida(duvidaId: string): Promise<void>;
  descartarDuvida(duvidaId: string): Promise<void>;
  restaurarDuvida(duvidaId: string): Promise<void>;
  /** Os aprovados, para ligar a dúvida a um. */
  listarConceitos(): Promise<Conceito[]>;
}

/** Os resultados de lista, simulado e prova (ADR 0054). */
export interface ApiDeTentativas {
  buscarTentativas(): Promise<Tentativa[]>;
  corrigirTentativa(tentativaId: string, correcao: CorrecaoDeTentativa): Promise<void>;
  /** Só as que ele viu na tela. */
  confirmarTentativas(tentativaIds: string[]): Promise<void>;
  /** Sai do caderno e fica guardada; a confirmada deixa de contar. */
  descartarTentativa(tentativaId: string): Promise<void>;
  restaurarTentativa(tentativaId: string): Promise<void>;
  /** Os aprovados, para trocar o conceito de uma questão. */
  listarConceitos(): Promise<Conceito[]>;
}

/** A parte "Erros" da aba Progresso. */
export interface ApiDeErros {
  buscarErros(): Promise<CadernoDeErros>;
  buscarTentativas(): Promise<Tentativa[]>;
  descartarTentativa(tentativaId: string): Promise<void>;
}

/** A tela do lembrete diário (ADR 0055). */
export interface ApiDeLembrete {
  buscarLembrete(): Promise<EstadoDoLembrete>;
  mudarHoraDoLembrete(hora: number): Promise<void>;
  /** Ligar de novo o mesmo aparelho não duplica. */
  ligarLembrete(aparelho: AparelhoDoLembrete): Promise<void>;
  desligarLembrete(endereco: string): Promise<void>;
  /** Manda um aviso de teste; `false` se o serviço de avisos não aceitou. */
  testarLembrete(endereco: string): Promise<boolean>;
}

/** A aba Conceitos (ADR 0030). */
export interface ApiDeConceitos {
  /** Os conceitos aprovados. */
  listarConceitos(): Promise<Conceito[]>;
  buscarCardsDoConceito(conceitoId: string): Promise<CardsDoConceito>;
  /** Do que ele precisa, para o que é base e o que foi tirado (ADR 0062). */
  buscarPrerequisitos(conceitoId: string): Promise<PrerequisitosDoConceito>;
  /** Liga, ou devolve o que foi tirado; o servidor recusa o ciclo. */
  ligarPrerequisito(conceitoId: string, prerequisitoId: string): Promise<void>;
  tirarPrerequisito(conceitoId: string, prerequisitoId: string): Promise<void>;
  /** Quanto há de evidência em cada um; não é o domínio (ADR 0062). */
  buscarEvidencia(conceitoIds: string[]): Promise<EvidenciaDoConceito[]>;
  /** Quantos cards ativos cada conceito tem; sem card ativo, o conceito não aparece. */
  contarCardsPorConceito(): Promise<CardsPorConceito[]>;
  suspenderConceito(conceitoId: string): Promise<void>;
  /** Devolve à revisão tudo o que está suspenso no conceito. */
  reativarConceito(conceitoId: string): Promise<void>;
  /** As áreas de onde saem os cards novos; vazio: todas (ADR 0059). */
  buscarFoco(): Promise<Foco>;
  mudarFocoDoCurso(cursoId: string, emFoco: boolean): Promise<void>;
  mudarFoco(area: string, emFoco: boolean): Promise<void>;
  /** O card nasce proposto e espera na aba Aprovar. */
  criarCard(conceitoId: string, frente: string, verso: string): Promise<void>;
}

/** A aba Progresso (ADR 0049). As contas vêm prontas do servidor. */
export interface ApiDeProgresso {
  buscarProgresso(recorte: Recorte): Promise<Progresso>;
  /** Os que tiveram "errei" ou "difícil" nos últimos 30 dias (ADR 0062). */
  buscarPrerequisitosComDificuldade(): Promise<PrerequisitoComDificuldade[]>;
  /** Sem ano, o servidor escolhe: o da época da retrospectiva ou o corrente. */
  buscarRetrospectiva(): Promise<Retrospectiva>;
}

export type Api = ApiDeRevisao &
  ApiDeAprovacao &
  ApiDeEspacos &
  ApiDaFila &
  ApiDeCursos &
  ApiDeDuvidas &
  ApiDeTentativas &
  ApiDeErros &
  ApiDeLembrete &
  ApiDeConceitos &
  ApiDeProgresso;

export function criarApi(baseUrl = "", buscar?: typeof fetch): Api {
  const cliente = createClient<paths>({ baseUrl, ...(buscar && { fetch: buscar }) });
  const noConceito = (conceitoId: string) => ({ params: { path: { conceito_id: conceitoId } } });
  const noCard = (cardId: string) => ({ params: { path: { card_id: cardId } } });
  const naDuvida = (duvidaId: string) => ({ params: { path: { duvida_id: duvidaId } } });
  const noEspaco = (espacoId: string) => ({ params: { path: { espaco_id: espacoId } } });
  const noCurso = (cursoId: string) => ({ params: { path: { curso_id: cursoId } } });
  const noModulo = (cursoId: string, moduloId: string) => ({
    params: { path: { curso_id: cursoId, modulo_id: moduloId } },
  });
  const noMaterial = (cursoId: string, moduloId: string, materialId: string) => ({
    params: { path: { curso_id: cursoId, modulo_id: moduloId, material_id: materialId } },
  });
  const naTentativa = (tentativaId: string) => ({
    params: { path: { tentativa_id: tentativaId } },
  });
  const naLigacao = (conceitoId: string, prerequisitoId: string) => ({
    params: { path: { conceito_id: conceitoId, prerequisito_id: prerequisitoId } },
  });
  return {
    buscarPrerequisitos: (conceitoId) =>
      comDados(() =>
        cliente.GET("/api/conceitos/{conceito_id}/prerequisitos", noConceito(conceitoId)),
      ),
    ligarPrerequisito: (conceitoId, prerequisitoId) =>
      semDados(() =>
        cliente.PUT(
          "/api/conceitos/{conceito_id}/prerequisitos/{prerequisito_id}",
          naLigacao(conceitoId, prerequisitoId),
        ),
      ),
    tirarPrerequisito: (conceitoId, prerequisitoId) =>
      semDados(() =>
        cliente.POST(
          "/api/conceitos/{conceito_id}/prerequisitos/{prerequisito_id}/remover",
          naLigacao(conceitoId, prerequisitoId),
        ),
      ),
    buscarEvidencia: (conceitoIds) =>
      comDados(() =>
        cliente.GET("/api/evidencia", { params: { query: { conceito_id: conceitoIds } } }),
      ),
    buscarPrerequisitosComDificuldade: () =>
      comDados(() => cliente.GET("/api/prerequisitos-com-dificuldade")),
    buscarSessao: (continuar, espacoId) =>
      comDados(() =>
        cliente.GET("/api/sessao", {
          params: {
            query: {
              ...(espacoId !== undefined && { espaco_id: espacoId }),
              ...(continuar && { continuar }),
            },
          },
        }),
      ),
    buscarEspacos: () => comDados(() => cliente.GET("/api/espacos")),
    buscarRevisaoDosEspacos: () => comDados(() => cliente.GET("/api/espacos/revisao")),
    criarEspaco: (nome) => semDados(() => cliente.POST("/api/espacos", { body: { nome } })),
    renomearEspaco: (espacoId, nome) =>
      semDados(() =>
        cliente.PUT("/api/espacos/{espaco_id}/nome", { ...noEspaco(espacoId), body: { nome } }),
      ),
    ordenarEspacos: (ids) => semDados(() => cliente.PUT("/api/espacos/ordem", { body: { ids } })),
    tirarEspaco: (espacoId) =>
      semDados(() => cliente.POST("/api/espacos/{espaco_id}/remover", noEspaco(espacoId))),
    moverArea: (area, espacoId) =>
      semDados(() =>
        cliente.PUT("/api/espacos/{espaco_id}/areas", { ...noEspaco(espacoId), body: { area } }),
      ),
    mudarMetaDoEspaco: (espacoId, meta) =>
      semDados(() =>
        cliente.PUT("/api/espacos/{espaco_id}/meta", { ...noEspaco(espacoId), body: { meta } }),
      ),
    buscarFila: () => comDados(() => cliente.GET("/api/fila-de-aprendizado")),
    buscarRetrospectiva: () => comDados(() => cliente.GET("/api/retrospectiva")),
    buscarProgresso: (recorte) =>
      comDados(() => cliente.GET("/api/progresso", { params: { query: { recorte } } })),
    mudarItemDaFila: (itemId, mudanca) =>
      semDados(() =>
        cliente.PATCH("/api/fila-de-aprendizado/{item_id}", {
          params: { path: { item_id: itemId } },
          body: mudanca,
        }),
      ),
    descartarItemDaFila: (itemId) =>
      semDados(() =>
        cliente.POST("/api/fila-de-aprendizado/{item_id}/descartar", {
          params: { path: { item_id: itemId } },
        }),
      ),
    restaurarItemDaFila: (itemId) =>
      semDados(() =>
        cliente.POST("/api/fila-de-aprendizado/{item_id}/restaurar", {
          params: { path: { item_id: itemId } },
        }),
      ),
    buscarCursos: () => comDados(() => cliente.GET("/api/cursos")),
    criarCurso: (dados) => semDados(() => cliente.POST("/api/cursos", { body: dados })),
    editarCurso: (cursoId, dados) =>
      semDados(() => cliente.PUT("/api/cursos/{curso_id}", { ...noCurso(cursoId), body: dados })),
    removerCurso: (cursoId) =>
      semDados(() => cliente.POST("/api/cursos/{curso_id}/remover", noCurso(cursoId))),
    restaurarCurso: (cursoId) =>
      semDados(() => cliente.POST("/api/cursos/{curso_id}/restaurar", noCurso(cursoId))),
    adicionarModulo: (cursoId, nome) =>
      semDados(() =>
        cliente.POST("/api/cursos/{curso_id}/modulos", { ...noCurso(cursoId), body: { nome } }),
      ),
    renomearModulo: (cursoId, moduloId, nome) =>
      semDados(() =>
        cliente.PUT("/api/cursos/{curso_id}/modulos/{modulo_id}", {
          ...noModulo(cursoId, moduloId),
          body: { nome },
        }),
      ),
    removerModulo: (cursoId, moduloId) =>
      semDados(() =>
        cliente.POST(
          "/api/cursos/{curso_id}/modulos/{modulo_id}/remover",
          noModulo(cursoId, moduloId),
        ),
      ),
    restaurarModulo: (cursoId, moduloId) =>
      semDados(() =>
        cliente.POST(
          "/api/cursos/{curso_id}/modulos/{modulo_id}/restaurar",
          noModulo(cursoId, moduloId),
        ),
      ),
    adicionarMaterial: (cursoId, moduloId, dados) =>
      semDados(() =>
        cliente.POST("/api/cursos/{curso_id}/modulos/{modulo_id}/materiais", {
          ...noModulo(cursoId, moduloId),
          body: dados,
        }),
      ),
    editarMaterial: (cursoId, moduloId, materialId, dados) =>
      semDados(() =>
        cliente.PUT("/api/cursos/{curso_id}/modulos/{modulo_id}/materiais/{material_id}", {
          ...noMaterial(cursoId, moduloId, materialId),
          body: dados,
        }),
      ),
    removerMaterial: (cursoId, moduloId, materialId) =>
      semDados(() =>
        cliente.POST(
          "/api/cursos/{curso_id}/modulos/{modulo_id}/materiais/{material_id}/remover",
          noMaterial(cursoId, moduloId, materialId),
        ),
      ),
    restaurarMaterial: (cursoId, moduloId, materialId) =>
      semDados(() =>
        cliente.POST(
          "/api/cursos/{curso_id}/modulos/{modulo_id}/materiais/{material_id}/restaurar",
          noMaterial(cursoId, moduloId, materialId),
        ),
      ),
    ligarConceitos: (cursoId, moduloId, conceitoIds) =>
      semDados(() =>
        cliente.PUT("/api/cursos/{curso_id}/modulos/{modulo_id}/conceitos", {
          ...noModulo(cursoId, moduloId),
          body: { conceito_ids: conceitoIds },
        }),
      ),
    buscarDuvidas: () => comDados(() => cliente.GET("/api/duvidas")),
    anotarDuvida: (pergunta, conceitoId) =>
      comDados(() => cliente.POST("/api/duvidas", { body: { pergunta, conceito_id: conceitoId } })),
    resolverDuvida: (duvidaId, entendimento) =>
      semDados(() =>
        cliente.POST("/api/duvidas/{duvida_id}/resolver", {
          ...naDuvida(duvidaId),
          body: { entendimento },
        }),
      ),
    reabrirDuvida: (duvidaId) =>
      semDados(() => cliente.POST("/api/duvidas/{duvida_id}/reabrir", naDuvida(duvidaId))),
    descartarDuvida: (duvidaId) =>
      semDados(() => cliente.POST("/api/duvidas/{duvida_id}/descartar", naDuvida(duvidaId))),
    restaurarDuvida: (duvidaId) =>
      semDados(() => cliente.POST("/api/duvidas/{duvida_id}/restaurar", naDuvida(duvidaId))),
    buscarTentativas: () => comDados(() => cliente.GET("/api/tentativas")),
    corrigirTentativa: (tentativaId, correcao) =>
      semDados(() =>
        cliente.PUT("/api/tentativas/{tentativa_id}", {
          ...naTentativa(tentativaId),
          body: correcao,
        }),
      ),
    confirmarTentativas: (tentativaIds) =>
      semDados(() =>
        cliente.POST("/api/tentativas/confirmar", { body: { tentativa_ids: tentativaIds } }),
      ),
    descartarTentativa: (tentativaId) =>
      semDados(() =>
        cliente.POST("/api/tentativas/{tentativa_id}/descartar", naTentativa(tentativaId)),
      ),
    restaurarTentativa: (tentativaId) =>
      semDados(() =>
        cliente.POST("/api/tentativas/{tentativa_id}/restaurar", naTentativa(tentativaId)),
      ),
    buscarErros: () => comDados(() => cliente.GET("/api/erros")),
    buscarLembrete: () => comDados(() => cliente.GET("/api/lembrete")),
    mudarHoraDoLembrete: (hora) => semDados(() => cliente.PUT("/api/lembrete", { body: { hora } })),
    ligarLembrete: (aparelho) =>
      semDados(() => cliente.POST("/api/lembrete/aparelhos", { body: aparelho })),
    desligarLembrete: (endereco) =>
      semDados(() => cliente.POST("/api/lembrete/aparelhos/desligar", { body: { endereco } })),
    testarLembrete: async (endereco) => {
      const { entregue } = await comDados(() =>
        cliente.POST("/api/lembrete/aparelhos/testar", { body: { endereco } }),
      );
      return entregue;
    },
    responder: (cardId, nota, confianca, aquecimento) =>
      comDados(() =>
        cliente.POST("/api/cards/{card_id}/resposta", {
          ...noCard(cardId),
          body: { nota, confianca: confianca ?? null, aquecimento: aquecimento ?? false },
        }),
      ),
    suspenderCard: (cardId) =>
      semDados(() => cliente.POST("/api/cards/{card_id}/suspender", noCard(cardId))),
    desfazerResposta: (revisaoId) =>
      semDados(() =>
        cliente.POST("/api/revisoes/{revisao_id}/desfazer", {
          params: { path: { revisao_id: revisaoId } },
        }),
      ),
    suspenderConceito: (conceitoId) =>
      semDados(() =>
        cliente.POST("/api/conceitos/{conceito_id}/suspender", noConceito(conceitoId)),
      ),
    reativarConceito: (conceitoId) =>
      semDados(() => cliente.POST("/api/conceitos/{conceito_id}/reativar", noConceito(conceitoId))),
    buscarFoco: () => comDados(() => cliente.GET("/api/foco")),
    mudarFocoDoCurso: (cursoId, emFoco) =>
      semDados(() =>
        cliente.PUT("/api/foco/curso", { body: { curso_id: cursoId, em_foco: emFoco } }),
      ),
    mudarFoco: (area, emFoco) =>
      semDados(() => cliente.PUT("/api/foco", { body: { area, em_foco: emFoco } })),
    listarSuspensos: () => comDados(() => cliente.GET("/api/suspensos")),
    corrigirCard: (cardId, frente, verso, tratarComoNovo, detalhes) =>
      semDados(() =>
        cliente.PUT("/api/cards/{card_id}/correcao", {
          ...noCard(cardId),
          body: { frente, verso, tratar_como_novo: tratarComoNovo, detalhes },
        }),
      ),
    reativarCard: (cardId) =>
      semDados(() => cliente.POST("/api/cards/{card_id}/reativar", noCard(cardId))),
    buscarAutomacao: () => comDados(() => cliente.GET("/api/automacao")),
    mudarAutomacao: (ligada, conferencia) =>
      semDados(() => cliente.PUT("/api/automacao", { body: { ligada, conferencia } })),
    aprovarTudo: (conceitoIds, cardIds) =>
      semDados(() =>
        cliente.POST("/api/propostas/aprovar-tudo", {
          body: { conceito_ids: conceitoIds, card_ids: cardIds },
        }),
      ),
    desfazerLote: () => semDados(() => cliente.POST("/api/propostas/desfazer-lote")),
    buscarArquivo: () => comDados(() => cliente.GET("/api/arquivo")),
    arquivarAreas: (areas) => semDados(() => cliente.POST("/api/arquivo", { body: { areas } })),
    trazerDeVolta: (areas) =>
      semDados(() => cliente.POST("/api/arquivo/restaurar", { body: { areas } })),
    listarConceitos: () =>
      comDados(() =>
        cliente.GET("/api/conceitos", { params: { query: { situacao: "aprovado" } } }),
      ),
    contarCardsPorConceito: () => comDados(() => cliente.GET("/api/cards-por-conceito")),
    buscarCardsDoConceito: (conceitoId) =>
      comDados(() => cliente.GET("/api/conceitos/{conceito_id}/cards", noConceito(conceitoId))),
    criarCard: (conceitoId, frente, verso) =>
      semDados(() =>
        cliente.POST("/api/conceitos/{conceito_id}/cards", {
          ...noConceito(conceitoId),
          body: { cards: [{ frente, verso }] },
        }),
      ),
    listarPropostas: () => comDados(() => cliente.GET("/api/propostas")),
    proporConceitoComCards: (proposta) =>
      semDados(() => cliente.POST("/api/propostas", { body: proposta })),
    editarConceito: (conceitoId, nome, area, nivel) =>
      semDados(() =>
        cliente.PUT("/api/conceitos/{conceito_id}", {
          ...noConceito(conceitoId),
          body: { nome, area, nivel },
        }),
      ),
    editarCard: (cardId, frente, verso, detalhes) =>
      semDados(() =>
        cliente.PUT("/api/cards/{card_id}", {
          ...noCard(cardId),
          body: { frente, verso, detalhes },
        }),
      ),
    aprovarConceito: (conceitoId) =>
      semDados(() => cliente.POST("/api/conceitos/{conceito_id}/aprovar", noConceito(conceitoId))),
    aprovarConceitoComCards: (conceitoId) =>
      semDados(() =>
        cliente.POST("/api/conceitos/{conceito_id}/aprovar-com-cards", noConceito(conceitoId)),
      ),
    descartarConceito: (conceitoId) =>
      semDados(() =>
        cliente.POST("/api/conceitos/{conceito_id}/descartar", noConceito(conceitoId)),
      ),
    aprovarCard: (cardId) =>
      semDados(() => cliente.POST("/api/cards/{card_id}/aprovar", noCard(cardId))),
    descartarCard: (cardId) =>
      semDados(() => cliente.POST("/api/cards/{card_id}/descartar", noCard(cardId))),
  };
}

/** O texto para mostrar de qualquer falha. */
export function mensagemDe(erro: unknown): string {
  if (erro instanceof ErroDaApi) return erro.message;
  return "Algo deu errado. Tente de novo.";
}

interface RespostaDoCliente<T> {
  data?: T;
  error?: unknown;
  response: Response;
}

async function comDados<T>(chamada: () => Promise<RespostaDoCliente<T>>): Promise<T> {
  const { data, error, response } = await semRede(chamada);
  if (data === undefined) throw falhaDoServidor(error, response);
  return data;
}

async function semDados(chamada: () => Promise<RespostaDoCliente<unknown>>): Promise<void> {
  const { error, response } = await semRede(chamada);
  if (!response.ok) throw falhaDoServidor(error, response);
}

async function semRede<T>(chamada: () => Promise<T>): Promise<T> {
  try {
    return await chamada();
  } catch {
    throw new ErroDaApi("Não consegui falar com o servidor. Ele está ligado?");
  }
}

function falhaDoServidor(corpo: unknown, resposta: Response): ErroDaApi {
  // Toda resposta de erro da API tem o formato ErroOut: {erro, mensagem} (ADR 0023).
  if (typeof corpo === "object" && corpo !== null && "mensagem" in corpo) {
    const { mensagem } = corpo;
    if (typeof mensagem === "string") return new ErroDaApi(mensagem, resposta.status);
  }
  return new ErroDaApi(`O servidor respondeu ${String(resposta.status)}.`, resposta.status);
}
