import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { ErroDaApi } from "../api/cliente";
import { ApiFalsa, umaAutomacao, umaProposta, umCardProposto, umSuspenso } from "../teste/apiFalsa";
import { Aprovacao } from "./Aprovacao";
import { contarEspera, type Espera } from "./formulario";

const HEAP = umaProposta("c1", {
  nome: "Heap",
  area: "Árvores",
  cards: [umCardProposto("k1", "O que é um heap?"), umCardProposto("k2", "Custo de inserir?")],
});

async function grupo(nome: string) {
  return screen.findByRole("region", { name: nome });
}

describe("Aprovacao", () => {
  it("mostra cada conceito com os cards propostos dele", async () => {
    render(<Aprovacao api={new ApiFalsa([HEAP])} />);

    const heap = await grupo("Heap");
    expect(within(heap).getByText("Árvores")).toBeInTheDocument();
    expect(within(heap).getByText("conceito proposto")).toBeInTheDocument();
    expect(within(heap).getByText("O que é um heap?")).toBeInTheDocument();
    expect(within(heap).getByText("verso k1")).toBeInTheDocument();
    expect(within(heap).getByRole("button", { name: "Aprovar tudo (2 cards)" })).toBeEnabled();
  });

  it("sem nada esperando, diz isso", async () => {
    render(<Aprovacao api={new ApiFalsa([])} />);

    expect(await screen.findByText("Nada esperando você")).toBeInTheDocument();
  });

  it("aprovar tudo manda uma decisão só e recarrega a lista", async () => {
    const api = new ApiFalsa([HEAP], []);
    const aoCarregar = vi.fn<(espera: Espera) => void>();
    const pendentes = () => aoCarregar.mock.calls.map(([espera]) => contarEspera(espera));
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} aoCarregar={aoCarregar} />);

    await usuario.click(
      within(await grupo("Heap")).getByRole("button", { name: "Aprovar tudo (2 cards)" }),
    );

    expect(await screen.findByText("Nada esperando você")).toBeInTheDocument();
    expect(api.acoes).toEqual(["aprovarConceitoComCards:c1"]);
    expect(pendentes()).toEqual([3, 0]);
  });

  it("dá para aprovar só o conceito", async () => {
    const api = new ApiFalsa([HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(
      within(await grupo("Heap")).getByRole("button", { name: "Aprovar só o conceito" }),
    );

    expect(api.acoes).toEqual(["aprovarConceito:c1"]);
  });

  it("descartar o conceito pede confirmação e avisa que os cards vão junto", async () => {
    const api = new ApiFalsa([HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const heap = await grupo("Heap");

    await usuario.click(within(heap).getByRole("button", { name: "Descartar conceito" }));
    expect(
      within(heap).getByText(/e os 2 cards propostos dele\? Não dá para desfazer\./),
    ).toBeVisible();
    await usuario.click(within(heap).getByRole("button", { name: "Cancelar" }));
    expect(api.acoes).toEqual([]);

    await usuario.click(within(heap).getByRole("button", { name: "Descartar conceito" }));
    await usuario.click(within(heap).getByRole("button", { name: "Sim, descartar" }));

    expect(api.acoes).toEqual(["descartarConceito:c1"]);
  });

  it("enquanto o conceito é proposto, card não se aprova sozinho", async () => {
    render(<Aprovacao api={new ApiFalsa([HEAP])} />);
    const card = await screen.findByRole("article", { name: "Card: O que é um heap?" });

    expect(within(card).queryByRole("button", { name: "Aprovar card" })).not.toBeInTheDocument();
    expect(within(card).getByRole("button", { name: "Descartar card" })).toBeInTheDocument();
  });

  it("card novo de conceito já aprovado: aprovar ou descartar um por um", async () => {
    const aprovado = umaProposta("c2", {
      nome: "Pilha",
      situacao: "aprovado",
      cards: [umCardProposto("k3", "LIFO?"), umCardProposto("k4", "Push?")],
    });
    const api = new ApiFalsa([aprovado]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const pilha = await grupo("Pilha");

    expect(within(pilha).getByText("conceito já aprovado")).toBeInTheDocument();
    expect(
      within(pilha).queryByRole("button", { name: "Descartar conceito" }),
    ).not.toBeInTheDocument();

    const lifo = within(pilha).getByRole("article", { name: "Card: LIFO?" });
    await usuario.click(within(lifo).getByRole("button", { name: "Aprovar card" }));
    const push = await screen.findByRole("article", { name: "Card: Push?" });
    await usuario.click(within(push).getByRole("button", { name: "Descartar card" }));
    await usuario.click(
      await within(await grupo("Pilha")).findByRole("button", { name: "Aprovar os 2 cards" }),
    );

    expect(api.acoes).toEqual(["aprovarCard:k3", "descartarCard:k4", "aprovarConceitoComCards:c2"]);
  });

  it("editar um card proposto", async () => {
    const api = new ApiFalsa([HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const card = await screen.findByRole("article", { name: "Card: O que é um heap?" });

    await usuario.click(within(card).getByRole("button", { name: "Editar card" }));
    const formulario = screen.getByRole("form", { name: "Editar card" });
    const frente = within(formulario).getByLabelText("Frente");
    await usuario.clear(frente);
    await usuario.type(frente, "O que é um min-heap?");
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual(["editarCard:k1:O que é um min-heap?:verso k1"]);
    expect(screen.queryByRole("form", { name: "Editar card" })).not.toBeInTheDocument();
  });

  it("editar o conceito, tirando a área", async () => {
    const api = new ApiFalsa([HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(
      within(await grupo("Heap")).getByRole("button", { name: "Editar conceito" }),
    );
    const formulario = screen.getByRole("form", { name: "Editar conceito" });
    await usuario.clear(within(formulario).getByLabelText("Nome do conceito"));
    await usuario.type(within(formulario).getByLabelText("Nome do conceito"), "Min-heap");
    await usuario.clear(within(formulario).getByLabelText("Área (opcional)"));
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual(["editarConceito:c1:Min-heap:null"]);
  });

  it("mostra o nível e não o perde ao editar o nome", async () => {
    const api = new ApiFalsa([{ ...HEAP, nivel: "avancado" }]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const heap = await grupo("Heap");
    expect(within(heap).getByText("Avançado")).toBeInTheDocument();

    await usuario.click(within(heap).getByRole("button", { name: "Editar conceito" }));
    const formulario = screen.getByRole("form", { name: "Editar conceito" });
    await usuario.clear(within(formulario).getByLabelText("Nome do conceito"));
    await usuario.type(within(formulario).getByLabelText("Nome do conceito"), "Min-heap");
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual(["editarConceito:c1:Min-heap:Árvores:avancado"]);
  });

  it("corrigir o nível antes de aprovar", async () => {
    const api = new ApiFalsa([HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(
      within(await grupo("Heap")).getByRole("button", { name: "Editar conceito" }),
    );
    const formulario = screen.getByRole("form", { name: "Editar conceito" });
    await usuario.selectOptions(
      within(formulario).getByLabelText("Nível (opcional)"),
      "Intermediário",
    );
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual(["editarConceito:c1:Heap:Árvores:intermediario"]);
  });

  it("criar um conceito novo com nível", async () => {
    const api = new ApiFalsa([]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(await screen.findByRole("button", { name: "Novo conceito" }));
    const formulario = screen.getByRole("form", { name: "Novo conceito" });
    await usuario.type(within(formulario).getByLabelText("Nome do conceito"), "Fila");
    await usuario.selectOptions(within(formulario).getByLabelText("Nível (opcional)"), "Básico");
    await usuario.click(within(formulario).getByRole("button", { name: "Criar proposta" }));

    expect(api.propostasCriadas).toEqual([
      { nome: "Fila", area: null, nivel: "basico", cards: [] },
    ]);
  });

  it("se o servidor recusar a edição, avisa e o formulário continua aberto", async () => {
    const api = new ApiFalsa([HEAP]);
    api.falhaNaProximaAcao = "A frente do card não pode ser vazia.";
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const card = await screen.findByRole("article", { name: "Card: O que é um heap?" });

    await usuario.click(within(card).getByRole("button", { name: "Editar card" }));
    await usuario.click(screen.getByRole("button", { name: "Salvar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "A frente do card não pode ser vazia.",
    );
    expect(screen.getByRole("form", { name: "Editar card" })).toBeInTheDocument();
  });

  it("criar um conceito novo com cards", async () => {
    const api = new ApiFalsa([], [umaProposta("c9", { nome: "Fila" })]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    await screen.findByText("Nada esperando você");

    await usuario.click(screen.getByRole("button", { name: "Novo conceito" }));
    const formulario = screen.getByRole("form", { name: "Novo conceito" });
    await usuario.type(within(formulario).getByLabelText("Nome do conceito"), "Fila");
    await usuario.type(within(formulario).getByLabelText("Frente do card 1"), "FIFO?");
    await usuario.type(within(formulario).getByLabelText("Verso do card 1"), "Primeiro a sair.");
    await usuario.click(within(formulario).getByRole("button", { name: "+ Adicionar card" }));
    await usuario.type(within(formulario).getByLabelText("Frente do card 2"), "Enfileirar?");
    await usuario.type(within(formulario).getByLabelText("Verso do card 2"), "No fim.");
    await usuario.click(within(formulario).getByRole("button", { name: "Criar proposta" }));

    expect(await grupo("Fila")).toBeInTheDocument();
    expect(api.propostasCriadas).toEqual([
      {
        nome: "Fila",
        area: null,
        cards: [
          { frente: "FIFO?", verso: "Primeiro a sair." },
          { frente: "Enfileirar?", verso: "No fim." },
        ],
      },
    ]);
    expect(screen.queryByRole("form", { name: "Novo conceito" })).not.toBeInTheDocument();
  });

  it("formulário novo incompleto avisa e não envia", async () => {
    const api = new ApiFalsa([]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(await screen.findByRole("button", { name: "Novo conceito" }));
    const formulario = screen.getByRole("form", { name: "Novo conceito" });
    await usuario.type(within(formulario).getByLabelText("Nome do conceito"), "Fila");
    await usuario.type(within(formulario).getByLabelText("Frente do card 1"), "só a frente");
    await usuario.click(within(formulario).getByRole("button", { name: "Criar proposta" }));

    expect(within(formulario).getByRole("alert")).toHaveTextContent(
      "Cada card precisa de frente e verso.",
    );
    expect(api.acoes).toEqual([]);
  });

  it("se a lista não carregar, avisa e deixa tentar de novo", async () => {
    const api = new ApiFalsa(new ErroDaApi("Não consegui falar com o servidor."), [HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Não consegui falar");
    await usuario.click(screen.getByRole("button", { name: "Tentar de novo" }));

    expect(await grupo("Heap")).toBeInTheDocument();
  });
});

describe("Fora da revisão", () => {
  function comUmSuspenso() {
    const api = new ApiFalsa([]);
    api.suspensos = [umSuspenso("k9", "Pergunta torta?")];
    return api;
  }

  async function lista() {
    return screen.findByRole("region", { name: "Fora da revisão" });
  }

  it("sem card suspenso, a seção não aparece", async () => {
    render(<Aprovacao api={new ApiFalsa([])} />);

    expect(await screen.findByText("Nada esperando você")).toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Fora da revisão" })).not.toBeInTheDocument();
  });

  it("traz de volta sem mudar", async () => {
    const api = comUmSuspenso();
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(within(await lista()).getByRole("button", { name: "Voltar sem mudar" }));

    expect(api.acoes).toEqual(["reativarCard:k9"]);
  });

  it("corrigir salva e já devolve à revisão", async () => {
    const api = comUmSuspenso();
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(within(await lista()).getByRole("button", { name: "Corrigir" }));
    const frente = screen.getByRole("textbox", { name: "Frente" });
    await usuario.clear(frente);
    await usuario.type(frente, "Pergunta certa?");
    await usuario.click(screen.getByRole("checkbox", { name: /card novo/i }));
    await usuario.click(screen.getByRole("button", { name: "Salvar e voltar" }));

    expect(api.acoes).toEqual(["corrigirCard:k9:Pergunta certa?:verso k9:novo", "reativarCard:k9"]);
  });
});

describe("Aprovação automática", () => {
  const interruptor = () => screen.findByRole("switch", { name: "Aprovação automática" });

  it("nasce desligada e liga com um toque", async () => {
    const api = new ApiFalsa([]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    expect(await interruptor()).not.toBeChecked();
    await usuario.click(await interruptor());

    expect(api.acoes).toEqual(["mudarAutomacao:true"]);
  });

  it("mostra por que um card ficou na fila", async () => {
    const retido = { ...umCardProposto("k1"), retido_por: "O assistente marcou como duvidoso." };
    render(<Aprovacao api={new ApiFalsa([umaProposta("c1", { cards: [retido] })])} />);

    expect(
      await screen.findByText("Ficou aqui: O assistente marcou como duvidoso."),
    ).toBeInTheDocument();
  });

  it("o que entrou sozinho esconde a resposta e pode sair da revisão", async () => {
    const api = new ApiFalsa([]);
    api.automacao = umaAutomacao({
      ligada: true,
      entraram: [
        {
          card_id: "k7",
          conceito_id: "c1",
          conceito: "Heap",
          area: null,
          frente: "Entrou?",
          verso: "Sim, sozinho.",
          entrou_em: "2026-12-02T12:00:00-03:00",
          conferencia: null,
        },
      ],
    });
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const lista = await screen.findByRole("region", { name: "Entrou sozinho" });

    expect(within(lista).queryByText("Sim, sozinho.")).not.toBeInTheDocument();
    await usuario.click(within(lista).getByRole("button", { name: "Conferir resposta" }));
    expect(within(lista).getByText("Sim, sozinho.")).toBeInTheDocument();
    await usuario.click(within(lista).getByRole("button", { name: "Tirar da revisão" }));

    expect(api.acoes).toEqual(["suspenderCard:k7"]);
  });

  it("aprovar tudo pede confirmação e manda só o que está na tela", async () => {
    const api = new ApiFalsa([HEAP]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(
      await screen.findByRole("button", { name: "Aprovar tudo o que espera (2 cards)" }),
    );
    expect(api.acoes).toEqual([]);
    await usuario.click(screen.getByRole("button", { name: "Sim, aprovar" }));

    expect(api.acoes).toEqual(["aprovarTudo:c1:k1,k2"]);
  });

  it("a conferência só aparece com a aprovação automática ligada, e liga com um toque", async () => {
    const api = new ApiFalsa([]);
    api.automacao = umaAutomacao({ ligada: true });
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(await screen.findByRole("switch", { name: /Conferir com o Claude/ }));

    expect(api.acoes).toEqual(["mudarAutomacao:true:conferencia:true"]);
  });

  it("sem a aprovação automática não há o que conferir", async () => {
    render(<Aprovacao api={new ApiFalsa([])} />);

    await interruptor();

    expect(screen.queryByRole("switch", { name: /Conferir com o Claude/ })).not.toBeInTheDocument();
  });

  it("diz quantos cards esperam a conferência e qual é cada um", async () => {
    const esperando = { ...umCardProposto("k1"), aguarda_conferencia: true };
    const api = new ApiFalsa([umaProposta("c1", { cards: [esperando] })]);
    api.automacao = umaAutomacao({ ligada: true, conferencia: true, esperando_conferencia: 1 });
    render(<Aprovacao api={api} />);

    expect(await screen.findByText(/1 card esperando a conferência/)).toBeInTheDocument();
    expect(screen.getByText(/Esperando a conferência do Claude/)).toBeInTheDocument();
  });

  it("o que foi corrigido mostra o motivo, e o texto antigo só junto com a resposta", async () => {
    const api = new ApiFalsa([]);
    api.automacao = umaAutomacao({
      ligada: true,
      conferencia: true,
      entraram: [
        {
          card_id: "k7",
          conceito_id: "c1",
          conceito: "Status HTTP",
          area: null,
          frente: "Não encontrado?",
          verso: "404",
          entrou_em: "2026-12-02T12:00:00-03:00",
          conferencia: {
            veredito: "corrigir",
            motivo: "A resposta estava errada.",
            modelo: "claude-opus-5-5",
            antes_frente: "Não encontrado?",
            antes_verso: "200",
          },
        },
      ],
    });
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const lista = await screen.findByRole("region", { name: "Entrou sozinho" });

    expect(within(lista).getByText(/Corrigido pelo Claude/)).toBeInTheDocument();
    expect(within(lista).queryByText(/200/)).not.toBeInTheDocument();
    await usuario.click(within(lista).getByRole("button", { name: "Conferir resposta" }));

    expect(within(lista).getByText("A resposta estava errada.")).toBeInTheDocument();
    expect(within(lista).getByText(/Antes: Não encontrado\? → 200/)).toBeInTheDocument();
  });

  it("o lote aprovado de uma vez pode voltar para a fila", async () => {
    const api = new ApiFalsa([]);
    api.automacao = umaAutomacao({
      lote: { aprovado_em: "2026-12-02T12:00:00-03:00", nao_vistos: 3 },
    });
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    expect(await screen.findByText(/3 cards ainda não vistos/)).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Devolver à fila" }));

    expect(api.acoes).toEqual(["desfazerLote"]);
  });
});

describe("Ficaram de fora (ADR 0060)", () => {
  const retido = { ...umCardProposto("k1"), retido_por: "O assistente marcou como duvidoso." };
  const proposta = umaProposta("c1", { nome: "Heap", cards: [retido] });

  it("com a automação ligada, o retido fica recolhido e não cobra", async () => {
    const api = new ApiFalsa([proposta]);
    api.automacao = umaAutomacao({ ligada: true });
    const aoCarregar = vi.fn<(espera: Espera) => void>();
    const pendentes = () => aoCarregar.mock.calls.map(([espera]) => contarEspera(espera));
    render(<Aprovacao api={api} aoCarregar={aoCarregar} />);

    expect(await screen.findByText("Ficaram de fora (1 card)")).toBeInTheDocument();
    expect(screen.getByText("Nada esperando você")).toBeInTheDocument();
    expect(pendentes().at(-1)).toBe(0);
  });

  it("com a automação desligada, continua esperando por ele", async () => {
    const aoCarregar = vi.fn<(espera: Espera) => void>();
    const pendentes = () => aoCarregar.mock.calls.map(([espera]) => contarEspera(espera));
    render(<Aprovacao api={new ApiFalsa([proposta])} aoCarregar={aoCarregar} />);

    await grupo("Heap");
    expect(screen.queryByText(/Ficaram de fora/)).not.toBeInTheDocument();
    expect(pendentes().at(-1)).toBe(2);
  });
});

describe("Arquivo", () => {
  it("guarda só as áreas marcadas", async () => {
    const api = new ApiFalsa([]);
    api.arquivo = {
      em_uso: [
        { area: "Grafos", cards: 35 },
        { area: "Java", cards: 4 },
      ],
      arquivadas: [],
    };
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(await screen.findByText("Escolher áreas para guardar"));
    await usuario.click(screen.getByRole("checkbox", { name: "Grafos (35 cards)" }));
    await usuario.click(screen.getByRole("button", { name: "Guardar 35 cards" }));

    expect(api.acoes).toEqual(["arquivarAreas:Grafos"]);
  });

  it("traz uma área de volta depois de confirmar", async () => {
    const api = new ApiFalsa([]);
    api.arquivo = { em_uso: [], arquivadas: [{ area: "Grafos", cards: 35 }] };
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);

    await usuario.click(await screen.findByRole("button", { name: "Trazer de volta" }));
    expect(api.acoes).toEqual([]);
    await usuario.click(screen.getByRole("button", { name: "Sim, trazer" }));

    expect(api.acoes).toEqual(["trazerDeVolta:Grafos"]);
  });
});

describe("Aprovacao de múltipla escolha e de termo (ADR 0056)", () => {
  const MULTIPLA = {
    ...umCardProposto("m1", "Qual estrutura tem a propriedade de heap?"),
    tipo: "multipla_escolha" as const,
    detalhes: { alternativas: ["Árvore binária", "Fila", "Pilha"], correta: 0 },
  };
  const TERMO = {
    ...umCardProposto("t1", "Idempotência"),
    tipo: "termo" as const,
    detalhes: { como_funciona: "Uma chave evita repetir.", onde_aparece: "Pagamentos." },
  };
  const PROPOSTA = umaProposta("c1", { nome: "Mensageria", cards: [MULTIPLA, TERMO] });

  it("mostra as alternativas com a certa marcada e as camadas do termo", async () => {
    render(<Aprovacao api={new ApiFalsa([PROPOSTA])} />);

    const multipla = await screen.findByRole("article", {
      name: "Card: Qual estrutura tem a propriedade de heap?",
    });
    expect(within(multipla).getByText("Múltipla escolha")).toBeInTheDocument();
    expect(within(multipla).getByText("Árvore binária")).toBeInTheDocument();
    expect(within(multipla).getByText("(certa)")).toBeInTheDocument();
    const termo = screen.getByRole("article", { name: "Card: Idempotência" });
    expect(within(termo).getByText("Como funciona")).toBeInTheDocument();
    expect(within(termo).getByText("Pagamentos.")).toBeInTheDocument();
  });

  it("edita as alternativas e a certa e manda os campos extras", async () => {
    const api = new ApiFalsa([PROPOSTA]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const card = await screen.findByRole("article", {
      name: "Card: Qual estrutura tem a propriedade de heap?",
    });

    await usuario.click(within(card).getByRole("button", { name: "Editar card" }));
    const formulario = screen.getByRole("form", { name: "Editar card" });
    expect(within(formulario).getByLabelText("Enunciado")).toBeInTheDocument();
    expect(within(formulario).getByLabelText("Explicação da certa")).toBeInTheDocument();
    await usuario.click(within(formulario).getByRole("button", { name: "Mais uma alternativa" }));
    await usuario.type(within(formulario).getByLabelText("Alternativa 4"), "Grafo");
    await usuario.click(within(formulario).getByLabelText("Alternativa 2 é a certa"));
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual([
      'editarCard:m1:Qual estrutura tem a propriedade de heap?:verso m1:detalhes={"alternativas":["Árvore binária","Fila","Pilha","Grafo"],"correta":1}',
    ]);
  });

  it("avisa antes de enviar quando faltam alternativas preenchidas", async () => {
    const api = new ApiFalsa([PROPOSTA]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const card = await screen.findByRole("article", {
      name: "Card: Qual estrutura tem a propriedade de heap?",
    });
    await usuario.click(within(card).getByRole("button", { name: "Editar card" }));
    const formulario = screen.getByRole("form", { name: "Editar card" });

    await usuario.clear(within(formulario).getByLabelText("Alternativa 2"));
    await usuario.type(within(formulario).getByLabelText("Alternativa 2"), "Árvore binária");
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(await within(formulario).findByRole("alert")).toHaveTextContent("não podem se repetir");
    expect(api.acoes).toEqual([]);
  });

  it("edita as camadas de um termo", async () => {
    const api = new ApiFalsa([PROPOSTA]);
    const usuario = userEvent.setup();
    render(<Aprovacao api={api} />);
    const card = await screen.findByRole("article", { name: "Card: Idempotência" });

    await usuario.click(within(card).getByRole("button", { name: "Editar card" }));
    const formulario = screen.getByRole("form", { name: "Editar card" });
    expect(within(formulario).getByLabelText("Termo")).toBeInTheDocument();
    expect(within(formulario).getByLabelText("O que é")).toBeInTheDocument();
    const onde = within(formulario).getByLabelText("Onde aparece");
    await usuario.clear(onde);
    await usuario.type(onde, "Filas e pagamentos.");
    await usuario.click(within(formulario).getByRole("button", { name: "Salvar" }));

    expect(api.acoes).toEqual([
      'editarCard:t1:Idempotência:verso t1:detalhes={"como_funciona":"Uma chave evita repetir.","onde_aparece":"Filas e pagamentos."}',
    ]);
  });
});
