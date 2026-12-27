// Fake da API para os testes das telas: respostas preparadas e anotação de cada chamada.
import {
  ErroDaApi,
  type Api,
  type Arquivo,
  type Automacao,
  type CadernoDeErros,
  type CorrecaoDeTentativa,
  type Tentativa,
  type CardDaProposta,
  type CardsDoConceito,
  type CardsPorConceito,
  type CardSuspenso,
  type Conceito,
  type DetalhesDoCard,
  type Curso,
  type DadosDoCurso,
  type DadosDoMaterial,
  type EspacoComAreas,
  type RevisaoDoEspaco,
  type Foco,
  type Duvida,
  type DuvidaRegistrada,
  type AparelhoDoLembrete,
  type EstadoDoLembrete,
  type ItemDaFila,
  type MudancaNaFila,
  type NivelDoConceito,
  type Confianca,
  type Nota,
  type PrerequisitosDoConceito,
  type Progresso,
  type EvidenciaDoConceito,
  type PrerequisitoComDificuldade,
  type PropostaNova,
  type Recorte,
  type Retrospectiva,
  type PropostasDoConceito,
  type Resposta,
  type Sessao,
} from "../api/cliente";

export function umaSessao(parcial: Partial<Sessao> = {}): Sessao {
  return {
    dia_de_estudo: "2026-12-02",
    vencidos: [],
    novos: [],
    aquecimento: [],
    aguardando: 0,
    proximo_vencimento: null,
    novos_hoje: 0,
    meta_de_novos: 10,
    ha_mais_novos: false,
    ...parcial,
  };
}

export function umEspaco(id: string, parcial: Partial<EspacoComAreas> = {}): EspacoComAreas {
  return { id, nome: `Espaço ${id}`, padrao: false, areas: [], ...parcial };
}

export function umaTentativa(id: string, parcial: Partial<Tentativa> = {}): Tentativa {
  return {
    tentativa_id: id,
    fonte: "lista",
    atividade: "Lista 2",
    questao: 1,
    feita_em: "2026-12-10",
    conceito_id: "c1",
    conceito: "TCP",
    conceito_aprovado: true,
    acertou: false,
    tipo_de_erro: "confusao",
    confianca: null,
    situacao: "proposta",
    ...parcial,
  };
}

export function umCadernoDeErros(parcial: Partial<CadernoDeErros> = {}): CadernoDeErros {
  return {
    desde: "2026-09-12",
    questoes: 0,
    erros: 0,
    tipos: [],
    padroes: [],
    conceitos: [],
    ...parcial,
  };
}

export function umCurso(id: string, parcial: Partial<Curso> = {}): Curso {
  return {
    id,
    nome: `Curso ${id}`,
    origem: "faculdade",
    codigo: null,
    nivel_alvo: null,
    so_acompanhar: false,
    removido: false,
    modulos: [],
    ...parcial,
  };
}

export function umaDuvida(id: string, parcial: Partial<Duvida> = {}): Duvida {
  return {
    duvida_id: id,
    pergunta: `pergunta ${id}`,
    origem: "outro",
    origem_detalhe: null,
    conceito_id: null,
    conceito: null,
    registrada_em: "2026-12-15T12:00:00Z",
    resolvida_em: null,
    entendimento: null,
    descartada_em: null,
    ...parcial,
  };
}

/** Para o teste ver o que seguiu para a API: nada se o card não tem campos extras. */
function sufixoDeDetalhes(detalhes: DetalhesDoCard | undefined): string {
  return detalhes === undefined ? "" : `:detalhes=${JSON.stringify(detalhes)}`;
}

export function umCardProposto(id: string, frente = `frente ${id}`): CardDaProposta {
  return {
    id,
    frente,
    verso: `verso ${id}`,
    origem: "manual",
    criado_em: "2026-12-02T12:00:00-03:00",
    aguarda_conferencia: false,
    tipo: "pergunta_resposta",
  };
}

export function umaProposta(
  conceitoId: string,
  parcial: Partial<PropostasDoConceito> = {},
): PropostasDoConceito {
  return {
    conceito_id: conceitoId,
    nome: `Conceito ${conceitoId}`,
    area: null,
    nivel: null,
    situacao: "proposto",
    cards: [],
    ...parcial,
  };
}

export function umSuspenso(id: string, frente = `frente ${id}`): CardSuspenso {
  return {
    card_id: id,
    conceito_id: "c1",
    conceito: "Heap",
    area: null,
    frente,
    verso: `verso ${id}`,
    tipo: "pergunta_resposta",
  };
}

export function umItemDaFila(id: string, parcial: Partial<ItemDaFila> = {}): ItemDaFila {
  return {
    item_id: id,
    nome: `Assunto ${id}`,
    area: "Sistemas Distribuídos",
    prioridade: "media",
    andamento: "pendente",
    origem: "projeto",
    origem_detalhe: null,
    contexto: `Motivo ${id}`,
    aprofundamento: null,
    registrado_em: "2026-12-02T12:00:00-03:00",
    conceito_id: null,
    descartado_em: null,
    ...parcial,
  };
}

export function umaAutomacao(parcial: Partial<Automacao> = {}): Automacao {
  return {
    ligada: false,
    mudada_em: null,
    entraram: [],
    lote: null,
    conferencia: false,
    esperando_conferencia: 0,
    ...parcial,
  };
}

const SEM_VOLUME = { respostas: 0, cards: 0, novos: 0 };

export function umProgresso(parcial: Partial<Progresso> = {}): Progresso {
  return {
    hoje: "2026-12-14",
    meta_de_novos: 10,
    volumes: { hoje: SEM_VOLUME, semana: SEM_VOLUME, mes: SEM_VOLUME, ano: SEM_VOLUME },
    ultimos_dias: [{ dia: "2026-12-14", respostas: 0, cards: 0 }],
    recorte: "mes",
    notas: { errei: 0, dificil: 0, bom: 0, facil: 0 },
    geral: { acertos: 0, respostas: 0, percentual: null, faixa: "dados_insuficientes" },
    areas: [],
    conceitos: [],
    confianca: [],
    sem_confianca: 0,
    achava_que_sabia: { total: 0, itens: [] },
    achava_que_nao: { total: 0, itens: [] },
    retrospectiva_do_ano: null,
    ...parcial,
  };
}

export function umaRetrospectiva(parcial: Partial<Retrospectiva> = {}): Retrospectiva {
  return {
    ano: 2026,
    em_epoca: true,
    volume: SEM_VOLUME,
    dias_com_revisao: 0,
    primeiro_dia: null,
    ultimo_dia: null,
    meses: Array.from({ length: 12 }, (_, i) => ({ mes: i + 1, respostas: 0, cards: 0 })),
    notas: { errei: 0, dificil: 0, bom: 0, facil: 0 },
    geral: { acertos: 0, respostas: 0, percentual: null, faixa: "dados_insuficientes" },
    onde_foi_melhor: [],
    pede_atencao: [],
    conceitos_revisados: 0,
    confianca: [],
    achava_que_sabia: 0,
    achava_que_nao: 0,
    ...parcial,
  };
}

/** Devolve as listas preparadas em ordem (a última se repete) e anota as chamadas. */
export class ApiFalsa implements Api {
  readonly chamadas: string[] = [];
  readonly propostasCriadas: PropostaNova[] = [];
  falhaNaProximaAcao: string | null = null;
  private readonly listas: (PropostasDoConceito[] | ErroDaApi)[];

  constructor(...listas: (PropostasDoConceito[] | ErroDaApi)[]) {
    this.listas = listas.length > 0 ? listas : [[]];
  }

  /** De que espaço foi pedida cada sessão. */
  readonly sessoes: (string | undefined)[] = [];

  buscarSessao(_continuar?: boolean, espacoId?: string): Promise<Sessao> {
    this.sessoes.push(espacoId);
    return Promise.resolve(umaSessao());
  }

  espacos: EspacoComAreas[] | ErroDaApi = [umEspaco("tec", { nome: "Tecnologia", padrao: true })];
  revisaoDosEspacos: RevisaoDoEspaco[] = [];

  buscarEspacos(): Promise<EspacoComAreas[]> {
    if (this.espacos instanceof ErroDaApi) return Promise.reject(this.espacos);
    return Promise.resolve(this.espacos);
  }

  buscarRevisaoDosEspacos(): Promise<RevisaoDoEspaco[]> {
    return Promise.resolve(this.revisaoDosEspacos);
  }

  criarEspaco(nome: string): Promise<void> {
    return this.acao(`criarEspaco:${nome}`).then(() => {
      if (this.espacos instanceof ErroDaApi) return;
      this.espacos = [...this.espacos, umEspaco(nome, { nome })];
    });
  }

  renomearEspaco(espacoId: string, nome: string): Promise<void> {
    return this.acao(`renomearEspaco:${espacoId}:${nome}`);
  }

  ordenarEspacos(espacoIds: string[]): Promise<void> {
    return this.acao(`ordenarEspacos:${espacoIds.join(",")}`);
  }

  tirarEspaco(espacoId: string): Promise<void> {
    return this.acao(`tirarEspaco:${espacoId}`);
  }

  moverArea(area: string, espacoId: string): Promise<void> {
    return this.acao(`moverArea:${area}:${espacoId}`);
  }

  mudarMetaDoEspaco(espacoId: string, meta: number): Promise<void> {
    return this.acao(`mudarMetaDoEspaco:${espacoId}:${String(meta)}`);
  }

  readonly respostas: { cardId: string; nota: Nota; confianca?: Confianca }[] = [];

  /** Os cards respondidos como aquecimento. */
  readonly doAquecimento: string[] = [];

  responder(
    cardId: string,
    nota: Nota,
    confianca?: Confianca,
    aquecimento?: boolean,
  ): Promise<Resposta> {
    this.respostas.push({ cardId, nota, confianca });
    if (aquecimento === true) this.doAquecimento.push(cardId);
    return Promise.resolve({
      revisao_id: `revisao-${String(this.respostas.length)}`,
      vence_em: "2026-12-05T12:00:00-03:00",
    });
  }

  desfazerResposta(revisaoId: string): Promise<void> {
    return this.acao(`desfazerResposta:${revisaoId}`);
  }

  retrospectiva: Retrospectiva | ErroDaApi = umaRetrospectiva();

  buscarRetrospectiva(): Promise<Retrospectiva> {
    if (this.retrospectiva instanceof ErroDaApi) return Promise.reject(this.retrospectiva);
    return Promise.resolve(this.retrospectiva);
  }

  progresso: Progresso | ErroDaApi = umProgresso();
  readonly recortes: Recorte[] = [];

  buscarProgresso(recorte: Recorte): Promise<Progresso> {
    this.recortes.push(recorte);
    if (this.progresso instanceof ErroDaApi) return Promise.reject(this.progresso);
    return Promise.resolve({ ...this.progresso, recorte });
  }

  /** Uma lista, ou a falha que a próxima busca devolve. */
  fila: ItemDaFila[] | ErroDaApi = [];

  buscarFila(): Promise<ItemDaFila[]> {
    if (this.fila instanceof ErroDaApi) return Promise.reject(this.fila);
    return Promise.resolve(this.fila);
  }

  mudarItemDaFila(itemId: string, mudanca: MudancaNaFila): Promise<void> {
    return this.acao(`mudarItemDaFila:${itemId}:${JSON.stringify(mudanca)}`);
  }

  descartarItemDaFila(itemId: string): Promise<void> {
    return this.acao(`descartarItemDaFila:${itemId}`).then(() => {
      this.marcarDescarte(itemId, "2026-12-14T12:00:00Z");
    });
  }

  restaurarItemDaFila(itemId: string): Promise<void> {
    return this.acao(`restaurarItemDaFila:${itemId}`).then(() => {
      this.marcarDescarte(itemId, null);
    });
  }

  private marcarDescarte(itemId: string, descartado_em: string | null): void {
    if (this.fila instanceof ErroDaApi) return;
    this.fila = this.fila.map((item) =>
      item.item_id === itemId ? { ...item, descartado_em } : item,
    );
  }

  cursos: Curso[] = [];

  buscarCursos(): Promise<Curso[]> {
    return Promise.resolve(this.cursos);
  }

  criarCurso(d: DadosDoCurso): Promise<void> {
    return this.acao(
      `criarCurso:${d.nome}:${d.origem}:${String(d.nivel_alvo)}:${String(d.so_acompanhar)}`,
    );
  }

  editarCurso(cursoId: string, d: DadosDoCurso): Promise<void> {
    return this.acao(`editarCurso:${cursoId}:${d.nome}`);
  }

  removerCurso(cursoId: string): Promise<void> {
    return this.acao(`removerCurso:${cursoId}`);
  }

  restaurarCurso(cursoId: string): Promise<void> {
    return this.acao(`restaurarCurso:${cursoId}`);
  }

  adicionarModulo(cursoId: string, nome: string): Promise<void> {
    return this.acao(`adicionarModulo:${cursoId}:${nome}`);
  }

  renomearModulo(cursoId: string, moduloId: string, nome: string): Promise<void> {
    return this.acao(`renomearModulo:${cursoId}:${moduloId}:${nome}`);
  }

  removerModulo(cursoId: string, moduloId: string): Promise<void> {
    return this.acao(`removerModulo:${cursoId}:${moduloId}`);
  }

  restaurarModulo(cursoId: string, moduloId: string): Promise<void> {
    return this.acao(`restaurarModulo:${cursoId}:${moduloId}`);
  }

  adicionarMaterial(cursoId: string, moduloId: string, d: DadosDoMaterial): Promise<void> {
    return this.acao(
      `adicionarMaterial:${cursoId}:${moduloId}:${d.titulo}:${d.tipo}:${String(d.endereco)}`,
    );
  }

  editarMaterial(c: string, m: string, id: string, d: DadosDoMaterial): Promise<void> {
    return this.acao(`editarMaterial:${c}:${m}:${id}:${d.titulo}`);
  }

  removerMaterial(cursoId: string, moduloId: string, materialId: string): Promise<void> {
    return this.acao(`removerMaterial:${cursoId}:${moduloId}:${materialId}`);
  }

  restaurarMaterial(cursoId: string, moduloId: string, materialId: string): Promise<void> {
    return this.acao(`restaurarMaterial:${cursoId}:${moduloId}:${materialId}`);
  }

  duvidas: Duvida[] | ErroDaApi = [];
  desfechoDaProxima: DuvidaRegistrada["desfecho"] = "criada";
  falhaAoAnotar: ErroDaApi | null = null;

  buscarDuvidas(): Promise<Duvida[]> {
    if (this.duvidas instanceof ErroDaApi) return Promise.reject(this.duvidas);
    return Promise.resolve(this.duvidas);
  }

  anotarDuvida(pergunta: string, conceitoId: string | null): Promise<DuvidaRegistrada> {
    this.chamadas.push(`anotarDuvida:${pergunta}:${String(conceitoId)}`);
    if (this.falhaAoAnotar !== null) return Promise.reject(this.falhaAoAnotar);
    const nova = umaDuvida(`nova-${String(this.acoes.length)}`, { pergunta });
    if (this.desfechoDaProxima === "criada" && !(this.duvidas instanceof ErroDaApi)) {
      this.duvidas = [nova, ...this.duvidas];
    }
    return Promise.resolve({ desfecho: this.desfechoDaProxima, duvida: nova });
  }

  resolverDuvida(duvidaId: string, entendimento: string): Promise<void> {
    return this.acao(`resolverDuvida:${duvidaId}:${entendimento}`).then(() => {
      this.mudarDuvida(duvidaId, {
        resolvida_em: "2026-12-16T12:00:00Z",
        entendimento: entendimento === "" ? null : entendimento,
      });
    });
  }

  reabrirDuvida(duvidaId: string): Promise<void> {
    return this.acao(`reabrirDuvida:${duvidaId}`).then(() => {
      this.mudarDuvida(duvidaId, { resolvida_em: null });
    });
  }

  descartarDuvida(duvidaId: string): Promise<void> {
    return this.acao(`descartarDuvida:${duvidaId}`).then(() => {
      this.mudarDuvida(duvidaId, { descartada_em: "2026-12-16T12:00:00Z" });
    });
  }

  restaurarDuvida(duvidaId: string): Promise<void> {
    return this.acao(`restaurarDuvida:${duvidaId}`).then(() => {
      this.mudarDuvida(duvidaId, { descartada_em: null });
    });
  }

  private mudarDuvida(duvidaId: string, mudanca: Partial<Duvida>): void {
    if (this.duvidas instanceof ErroDaApi) return;
    this.duvidas = this.duvidas.map((d) => (d.duvida_id === duvidaId ? { ...d, ...mudanca } : d));
  }

  tentativas: Tentativa[] = [];
  lembrete: EstadoDoLembrete = { chave_publica: "chave-do-servidor", hora: 20, aparelhos: 0 };

  buscarLembrete(): Promise<EstadoDoLembrete> {
    return Promise.resolve(this.lembrete);
  }

  mudarHoraDoLembrete(hora: number): Promise<void> {
    this.lembrete = { ...this.lembrete, hora };
    return this.acao(`mudarHoraDoLembrete:${String(hora)}`);
  }

  ligarLembrete(aparelho: AparelhoDoLembrete): Promise<void> {
    return this.acao(`ligarLembrete:${aparelho.endereco}`);
  }

  desligarLembrete(endereco: string): Promise<void> {
    return this.acao(`desligarLembrete:${endereco}`);
  }

  async testarLembrete(endereco: string): Promise<boolean> {
    await this.acao(`testarLembrete:${endereco}`);
    return true;
  }

  caderno: CadernoDeErros = umCadernoDeErros();

  buscarTentativas(): Promise<Tentativa[]> {
    return Promise.resolve(this.tentativas);
  }

  buscarErros(): Promise<CadernoDeErros> {
    return Promise.resolve(this.caderno);
  }

  corrigirTentativa(tentativaId: string, correcao: CorrecaoDeTentativa): Promise<void> {
    return this.acao(`corrigirTentativa:${tentativaId}:${JSON.stringify(correcao)}`);
  }

  confirmarTentativas(tentativaIds: string[]): Promise<void> {
    return this.acao(`confirmarTentativas:${tentativaIds.join(",")}`).then(() => {
      this.mudarSituacao(tentativaIds, "confirmada");
    });
  }

  descartarTentativa(tentativaId: string): Promise<void> {
    return this.acao(`descartarTentativa:${tentativaId}`).then(() => {
      this.mudarSituacao([tentativaId], "descartada");
    });
  }

  restaurarTentativa(tentativaId: string): Promise<void> {
    return this.acao(`restaurarTentativa:${tentativaId}`).then(() => {
      this.mudarSituacao([tentativaId], "proposta");
    });
  }

  private mudarSituacao(ids: string[], situacao: Tentativa["situacao"]): void {
    this.tentativas = this.tentativas.map((t) =>
      ids.includes(t.tentativa_id) ? { ...t, situacao } : t,
    );
  }

  conceitos: Conceito[] = [];
  falhaAoListarConceitos: ErroDaApi | null = null;
  cardsDoConceito: CardsDoConceito = { cards: [], suspensos: 0, arquivados: 0 };

  listarConceitos(): Promise<Conceito[]> {
    if (this.falhaAoListarConceitos !== null) return Promise.reject(this.falhaAoListarConceitos);
    return Promise.resolve(this.conceitos);
  }

  prerequisitos: PrerequisitosDoConceito = { precisa_de: [], base_para: [], tirados: [] };

  buscarPrerequisitos(): Promise<PrerequisitosDoConceito> {
    return Promise.resolve(this.prerequisitos);
  }

  evidencia: EvidenciaDoConceito[] = [];

  buscarEvidencia(conceitoIds: string[]): Promise<EvidenciaDoConceito[]> {
    return Promise.resolve(this.evidencia.filter((e) => conceitoIds.includes(e.conceito_id)));
  }

  comDificuldade: PrerequisitoComDificuldade[] = [];

  buscarPrerequisitosComDificuldade(): Promise<PrerequisitoComDificuldade[]> {
    return Promise.resolve(this.comDificuldade);
  }

  ligarPrerequisito(conceitoId: string, prerequisitoId: string): Promise<void> {
    return this.acao(`ligarPrerequisito:${conceitoId}:${prerequisitoId}`);
  }

  tirarPrerequisito(conceitoId: string, prerequisitoId: string): Promise<void> {
    return this.acao(`tirarPrerequisito:${conceitoId}:${prerequisitoId}`);
  }

  cardsPorConceito: CardsPorConceito[] = [];

  contarCardsPorConceito(): Promise<CardsPorConceito[]> {
    return Promise.resolve(this.cardsPorConceito);
  }

  buscarCardsDoConceito(): Promise<CardsDoConceito> {
    return Promise.resolve(this.cardsDoConceito);
  }

  criarCard(conceitoId: string, frente: string, verso: string): Promise<void> {
    return this.acao(`criarCard:${conceitoId}:${JSON.stringify([frente, verso])}`);
  }

  suspensos: CardSuspenso[] = [];
  automacao: Automacao = umaAutomacao();

  buscarAutomacao(): Promise<Automacao> {
    return Promise.resolve(this.automacao);
  }

  mudarAutomacao(ligada: boolean, conferencia?: boolean): Promise<void> {
    const sufixo = conferencia === undefined ? "" : `:conferencia:${String(conferencia)}`;
    return this.acao(`mudarAutomacao:${String(ligada)}${sufixo}`);
  }

  aprovarTudo(conceitoIds: string[], cardIds: string[]): Promise<void> {
    return this.acao(`aprovarTudo:${conceitoIds.join(",")}:${cardIds.join(",")}`);
  }

  desfazerLote(): Promise<void> {
    return this.acao("desfazerLote");
  }

  arquivo: Arquivo = { em_uso: [], arquivadas: [] };

  buscarArquivo(): Promise<Arquivo> {
    return Promise.resolve(this.arquivo);
  }

  arquivarAreas(areas: (string | null)[]): Promise<void> {
    return this.acao(`arquivarAreas:${areas.join(",")}`);
  }

  trazerDeVolta(areas: (string | null)[]): Promise<void> {
    return this.acao(`trazerDeVolta:${areas.join(",")}`);
  }

  listarSuspensos(): Promise<CardSuspenso[]> {
    return Promise.resolve(this.suspensos);
  }

  suspenderCard(cardId: string): Promise<void> {
    return this.acao(`suspenderCard:${cardId}`);
  }

  suspenderConceito(conceitoId: string): Promise<void> {
    return this.acao(`suspenderConceito:${conceitoId}`);
  }

  reativarConceito(conceitoId: string): Promise<void> {
    return this.acao(`reativarConceito:${conceitoId}`);
  }

  foco: string[] = [];

  cursosEmFoco: string[] = [];

  buscarFoco(): Promise<Foco> {
    return Promise.resolve({ areas: this.foco, cursos: this.cursosEmFoco });
  }

  mudarFocoDoCurso(cursoId: string, emFoco: boolean): Promise<void> {
    return this.acao(`mudarFocoDoCurso:${cursoId}:${String(emFoco)}`).then(() => {
      const outros = this.cursosEmFoco.filter((c) => c !== cursoId);
      this.cursosEmFoco = emFoco ? [...outros, cursoId] : outros;
    });
  }

  ligarConceitos(cursoId: string, moduloId: string, conceitoIds: string[]): Promise<void> {
    return this.acao(`ligarConceitos:${cursoId}:${moduloId}:${conceitoIds.join(",")}`);
  }

  mudarFoco(area: string, emFoco: boolean): Promise<void> {
    return this.acao(`mudarFoco:${area}:${String(emFoco)}`).then(() => {
      const outras = this.foco.filter((a) => a !== area);
      this.foco = emFoco ? [...outras, area] : outras;
    });
  }

  corrigirCard(
    cardId: string,
    frente: string,
    verso: string,
    tratarComoNovo: boolean,
    detalhes?: DetalhesDoCard,
  ): Promise<void> {
    const sufixo = (tratarComoNovo ? ":novo" : "") + sufixoDeDetalhes(detalhes);
    return this.acao(`corrigirCard:${cardId}:${frente}:${verso}${sufixo}`);
  }

  reativarCard(cardId: string): Promise<void> {
    return this.acao(`reativarCard:${cardId}`);
  }

  listarPropostas(): Promise<PropostasDoConceito[]> {
    this.chamadas.push("listarPropostas");
    const proxima = this.listas.length > 1 ? this.listas.shift() : this.listas[0];
    if (proxima === undefined) return Promise.resolve([]);
    if (proxima instanceof ErroDaApi) return Promise.reject(proxima);
    return Promise.resolve(proxima);
  }

  proporConceitoComCards(proposta: PropostaNova): Promise<void> {
    this.propostasCriadas.push(proposta);
    return this.acao("proporConceitoComCards");
  }

  editarConceito(
    conceitoId: string,
    nome: string,
    area: string | null,
    nivel: NivelDoConceito | null,
  ): Promise<void> {
    const sufixo = nivel === null ? "" : `:${nivel}`;
    return this.acao(`editarConceito:${conceitoId}:${nome}:${String(area)}${sufixo}`);
  }

  editarCard(
    cardId: string,
    frente: string,
    verso: string,
    detalhes?: DetalhesDoCard,
  ): Promise<void> {
    return this.acao(`editarCard:${cardId}:${frente}:${verso}${sufixoDeDetalhes(detalhes)}`);
  }

  aprovarConceito(conceitoId: string): Promise<void> {
    return this.acao(`aprovarConceito:${conceitoId}`);
  }

  aprovarConceitoComCards(conceitoId: string): Promise<void> {
    return this.acao(`aprovarConceitoComCards:${conceitoId}`);
  }

  descartarConceito(conceitoId: string): Promise<void> {
    return this.acao(`descartarConceito:${conceitoId}`);
  }

  aprovarCard(cardId: string): Promise<void> {
    return this.acao(`aprovarCard:${cardId}`);
  }

  descartarCard(cardId: string): Promise<void> {
    return this.acao(`descartarCard:${cardId}`);
  }

  /** As chamadas que mudam algo (sem as leituras da lista). */
  get acoes(): string[] {
    return this.chamadas.filter((chamada) => chamada !== "listarPropostas");
  }

  private acao(descricao: string): Promise<void> {
    const falha = this.falhaNaProximaAcao;
    this.falhaNaProximaAcao = null;
    if (falha !== null) return Promise.reject(new ErroDaApi(falha));
    this.chamadas.push(descricao);
    return Promise.resolve();
  }
}
