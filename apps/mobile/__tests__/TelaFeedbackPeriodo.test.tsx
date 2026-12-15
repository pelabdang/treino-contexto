// Feedback de semana e quinzena do professor (#773, spec docs/design/telas/feedback-professor.md, Parte 4): um teste por estado, contra a API falsa
// (scripts/api-falsa-feedback-professor.js, formato do adendo 25) e contra servidores de uma rota. Dado sintético.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";
import { AccessibilityInfo, Dimensions, StyleSheet } from "react-native";

import { AVISO_NOMES_PERIODO, TelaFeedbackPeriodo, TEXTOS_PERIODO } from "../src/componentes/TelaFeedbackPeriodo";
import type { DadosTelaPeriodo, EscopoPeriodo } from "../src/feedbackProfessor/periodo";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(60000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const ALUNOS = [101, 102, 103, 104].map((id) => ({ atleta_id: id, nome: id === 101 ? "Ana Modelo" : `Aluno ${id}` }));

/** Uma API falsa NOVA por teste (o envio grava na memória dela). */
function novaFalsa() {
  let falsa: any;
  jest.isolateModules(() => {
    falsa = require("../scripts/api-falsa-feedback-professor.js");
  });
  const f = jest.fn(
    (input: RequestInfo | URL, init?: RequestInit) =>
      new Promise<Response>((res) => {
        const u = new URL(String(input));
        const falar = (status: number, corpo?: unknown) => res(resposta(status, corpo));
        const lerJson = async () => JSON.parse(String(init?.body));
        if (!falsa.atender({ req: { method: init?.method ?? "GET" }, pathname: u.pathname, searchParams: u.searchParams, falar, lerJson, alunosDe: () => ALUNOS })) res(resposta(404, {}));
      }),
  ) as unknown as jest.Mock & typeof fetch;
  return { falsa, f };
}

const props = () => ({ aoVoltar: jest.fn(), aoConcluir: jest.fn(), aoIrParaAlunos: jest.fn(), aoMudarPendencia: jest.fn() });
async function abrir(f: typeof fetch, escopo: EscopoPeriodo = "semana", atletaId = 101, p = props()) {
  await render(<TelaFeedbackPeriodo apiUrl="http://api.teste" professorId={1} atletaId={atletaId} escopo={escopo} fetchFn={f} {...p} />);
  return p;
}
const pronto = () => screen.findByTestId("campo-feedback");
const digitar = (t: string) => fireEvent.changeText(screen.getByTestId("campo-feedback"), t);
const campo = () => screen.getByTestId("campo-feedback").props.value as string;
const desligado = (id: string) => screen.getByTestId(id).props.accessibilityState.disabled === true;
const urls = (f: jest.Mock) => f.mock.calls.map((c) => `${(c[1] as RequestInit | undefined)?.method ?? "GET"} ${String(c[0]).replace("http://api.teste/professores/1/alunos/101/feedbacks", "")}`);
const corpoDe = (f: jest.Mock, metodo: string) => JSON.parse(String((f.mock.calls.find((c) => (c[1] as RequestInit)?.method === metodo)![1] as RequestInit).body));

/** Abre a folha e escolhe o período pela chave. */
async function escolher(secao: "enviado" | "recente", inicio: string) {
  await fireEvent.press(screen.getByTestId("botao-periodo"));
  await fireEvent.press(await screen.findByTestId(`periodo-${secao}-${inicio}`));
}

let anuncios: jest.SpyInstance;
beforeEach(() => {
  anuncios = jest.spyOn(AccessibilityInfo, "announceForAccessibility").mockImplementation(() => {});
  anuncios.mockClear();
});
afterEach(() => jest.restoreAllMocks());
const anunciou = (t: string) => anuncios.mock.calls.some((c) => c[0] === t);

describe("abrir: o último período fechado", () => {
  it("semana: título, período, aviso de nomes, resumo, campo, contador 0/1.000, Enviar desligado, rodapé", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(urls(f)[0]).toBe("GET ?escopo=semana"); // sem periodo_inicio: a API devolve o último fechado
    for (const t of ["Feedback da semana", "Semana de 07/12 a 13/12", "Seu feedback para Ana", "0/1.000", "Enviar para Ana", "Usar rascunho da IA", "Ana lê este texto no resumo da semana.", "Ana Modelo", "RESUMO DO PERÍODO"]) {
      expect(screen.getByText(t)).toBeTruthy();
    }
    expect(screen.getByText(AVISO_NOMES_PERIODO)).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    expect(screen.queryByTestId("apagar-feedback")).toBeNull();
    expect(screen.queryByTestId("linha-fora-da-janela")).toBeNull();
    expect(screen.getByTestId("botao-periodo").props.accessibilityLabel).toBe("Semana de 07/12 a 13/12, trocar período");
  });

  it("quinzena: título próprio, rodapé 'da quinzena' e a quinzena que termina no último domingo fechado", async () => {
    const { f } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    expect(screen.getByText("Feedback da quinzena")).toBeTruthy();
    expect(screen.getByText("Quinzena de 30/11 a 13/12")).toBeTruthy();
    expect(screen.getByText("Ana lê este texto no resumo da quinzena.")).toBeTruthy();
  });

  it("o aviso de nomes é o que a API mandar em aviso_nomes", async () => {
    const { f } = novaFalsa();
    const base = f.getMockImplementation()!;
    f.mockImplementation(async (i: RequestInfo | URL, init?: RequestInit) => {
      const r = await base(i, init);
      return resposta(200, { ...(await r.json()), aviso_nomes: "Aviso sintético da API." });
    });
    await abrir(f);
    await pronto();
    expect(screen.getByText("Aviso sintético da API.")).toBeTruthy();
    expect(screen.queryByText(AVISO_NOMES_PERIODO)).toBeNull();
  });
});

describe("botão do período desligado", () => {
  it("carregando de primeira: desligado, sem a seta e com a cor de desligado", async () => {
    await abrir(jest.fn(() => new Promise<Response>(() => {})) as unknown as typeof fetch);
    const botao = screen.getByTestId("botao-periodo");
    expect(botao.props.accessibilityState.disabled).toBe(true);
    expect(within(botao).queryByText("[expand-more]", { includeHiddenElements: true })).toBeNull();
    expect(["#9A9890", "#5E656A"]).toContain(StyleSheet.flatten(screen.getByTestId("texto-periodo").props.style).color); // texto-desligado, claro ou escuro
    await fireEvent.press(botao);
    expect(screen.queryByTestId("folha-periodo")).toBeNull();
  });

  it("erro de primeira: continua desligado e sem a seta; com o período carregado a seta volta", async () => {
    await abrir(jest.fn(async () => resposta(500, { detail: "x" })) as unknown as typeof fetch);
    await screen.findByTestId("estado-erro");
    expect(screen.getByTestId("botao-periodo").props.accessibilityState.disabled).toBe(true);
    expect(within(screen.getByTestId("botao-periodo")).queryByText("[expand-more]", { includeHiddenElements: true })).toBeNull();
    await screen.unmount();
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(screen.getByTestId("botao-periodo").props.accessibilityState.disabled).toBe(false);
    expect(within(screen.getByTestId("botao-periodo")).getByText("[expand-more]", { includeHiddenElements: true })).toBeTruthy();
  });
});

describe("estados de carga", () => {
  it("carregando: esqueleto e o aviso de nomes já visível, sem o resumo", async () => {
    await abrir(jest.fn(() => new Promise<Response>(() => {})) as unknown as typeof fetch);
    expect(screen.getByText("Carregando...")).toBeTruthy();
    expect(screen.getByText(AVISO_NOMES_PERIODO)).toBeTruthy();
    expect(screen.queryByTestId("resumo-periodo")).toBeNull();
    expect(screen.queryByTestId("campo-feedback")).toBeNull();
  });

  it("erro ao carregar: tela cheia com a frase e 'Tentar de novo'; o aviso continua", async () => {
    const { f } = novaFalsa();
    const base = f.getMockImplementation()!;
    let vezes = 0;
    f.mockImplementation(async (i: RequestInfo | URL, init?: RequestInit) => (++vezes === 1 ? resposta(500, { detail: "x" }) : base(i, init)));
    await abrir(f);
    expect(await screen.findByText(TEXTOS_PERIODO.erroCarregar)).toBeTruthy();
    expect(screen.getByText(AVISO_NOMES_PERIODO)).toBeTruthy();
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    expect(await pronto()).toBeTruthy();
  });

  it("sem conexão com o servidor: mensagem própria e tentar de novo", async () => {
    await abrir(jest.fn(async () => { throw new TypeError("rede"); }) as unknown as typeof fetch);
    expect(await screen.findByText(TEXTOS_PERIODO.semServidor)).toBeTruthy();
    expect(screen.getByTestId("tentar-de-novo")).toBeTruthy();
  });

  it("conexão desfeita (404): tela cheia, 'Voltar para Alunos', o texto digitado é descartado", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f, "semana", 103);
    expect(await screen.findByText(TEXTOS_PERIODO.desfeita)).toBeTruthy();
    expect(screen.queryByTestId("campo-feedback")).toBeNull();
    await fireEvent.press(screen.getByTestId("voltar-para-alunos"));
    expect(p.aoIrParaAlunos).toHaveBeenCalled();
  });

  it("outro 404 (rota que a API ainda não tem) é erro de carga, não conexão desfeita", async () => {
    await abrir(jest.fn(async () => resposta(404, { detail: "Not Found" })) as unknown as typeof fetch);
    expect(await screen.findByText(TEXTOS_PERIODO.erroCarregar)).toBeTruthy();
    expect(screen.queryByTestId("conexao-desfeita")).toBeNull();
  });
});

describe("resumo do período", () => {
  it("cada frase é um item de lista, inteira, na ordem da API; sem numberOfLines", async () => {
    const { f, falsa } = novaFalsa();
    await abrir(f);
    await pronto();
    const frases: string[] = falsa.FRASES.FRASES_SEMANA;
    frases.forEach((fr, i) => {
      const item = screen.getByTestId(`frase-${i}`);
      expect(within(item).getByText(fr)).toBeTruthy();
      expect(item.props.accessibilityLabel).toBe(`${fr}. Item ${i + 1} de ${frases.length}`);
      expect(within(item).getByText(fr).props.numberOfLines).toBeUndefined();
    });
  });

  it("a frase mais longa permitida (90 caracteres) aparece inteira na quinzena", async () => {
    const { f, falsa } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    expect(falsa.FRASES.FRASE_MAIS_LONGA).toHaveLength(90);
    expect(screen.getByText(falsa.FRASES.FRASE_MAIS_LONGA)).toBeTruthy();
  });

  it("quinzena: a frase da forma vem da API como 'do domingo anterior à quinzena' e não há linha fixa do plano B (#848)", async () => {
    const { f } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    expect(screen.getByText("CTL: 1,0 abaixo do domingo anterior à quinzena.")).toBeTruthy();
    expect(screen.queryByTestId("linha-quinzena")).toBeNull();
    expect(screen.queryByText(/Na quinzena, a diferença da forma/)).toBeNull();
  });

  it("semana: a frase fica 'do domingo anterior'", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(screen.getByText("CTL: 1,0 abaixo do domingo anterior.")).toBeTruthy();
  });

  it("fora da janela o resumo vem normalmente (como a API real) e só o rascunho some", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("enviado", "2025-11-17");
    await waitFor(() => expect(screen.getByText("Período com mais de 12 semanas: só é possível editar ou apagar.")).toBeTruthy());
    expect(screen.getByTestId("resumo-periodo")).toBeTruthy();
    expect(screen.queryByTestId("usar-rascunho")).toBeNull();
  });

  it("sem treinos: só 'Sem treinos nesta semana.', sem rascunho, campo livre para escrever à mão", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-11-23");
    await waitFor(() => expect(screen.getByText("Sem treinos nesta semana.")).toBeTruthy());
    expect(screen.queryByTestId("frase-0")).toBeNull();
    expect(screen.queryByTestId("usar-rascunho")).toBeNull();
    await digitar("Semana de descanso combinada.");
    expect(desligado("enviar")).toBe(false);
  });

  it("sem treinos na quinzena: 'Sem treinos nesta quinzena.' e sem a linha do plano B", async () => {
    const { f } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    await escolher("recente", "2026-11-16");
    await waitFor(() => expect(screen.getByText("Sem treinos nesta quinzena.")).toBeTruthy());
    expect(screen.queryByTestId("linha-quinzena")).toBeNull();
  });

  it("dado faltando (frases vazias e sem texto): o cartão não aparece e nada é inventado", async () => {
    const { f } = novaFalsa();
    const base = f.getMockImplementation()!;
    f.mockImplementation(async (i: RequestInfo | URL, init?: RequestInit) => {
      const d = await (await base(i, init)).json();
      return resposta(200, { ...d, resumo_periodo: { frases: [], sem_treinos_texto: null } });
    });
    await abrir(f);
    await pronto();
    expect(screen.queryByTestId("resumo-periodo")).toBeNull();
  });
});

describe("contador e limite", () => {
  it("o limite vem da API (limite_caracteres), nunca fixo", async () => {
    const { f } = novaFalsa();
    const base = f.getMockImplementation()!;
    f.mockImplementation(async (i: RequestInfo | URL, init?: RequestInit) => resposta(200, { ...(await (await base(i, init)).json()), limite_caracteres: 500 }));
    await abrir(f);
    await pronto();
    expect(screen.getByText("0/500")).toBeTruthy();
    await digitar("a".repeat(501));
    expect(screen.getByText("Passou do limite em 1 caracteres.")).toBeTruthy();
  });

  it("digitando: o contador atualiza e Enviar liga", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("a".repeat(120));
    expect(screen.getByText("120/1.000")).toBeTruthy();
    expect(desligado("enviar")).toBe(false);
  });

  it("conta pontos de código, como a API: um emoji é 1", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("ab😀\n");
    expect(screen.getByText("4/1.000")).toBeTruthy();
  });

  it("a partir de 90% o contador ganha o ícone e o leitor de tela é avisado uma vez, sem ler cada tecla", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("a".repeat(899));
    expect(within(screen.getByTestId("contador")).queryByText("[info-outline]", { includeHiddenElements: true })).toBeNull();
    await digitar("a".repeat(900));
    expect(within(screen.getByTestId("contador")).getByText("[info-outline]", { includeHiddenElements: true })).toBeTruthy();
    expect(anuncios.mock.calls.filter((c) => c[0] === "900 de 1.000 caracteres")).toHaveLength(1);
    await digitar("a".repeat(910));
    expect(anuncios.mock.calls.filter((c) => String(c[0]).includes("caracteres"))).toHaveLength(1);
    expect(screen.getByTestId("contador").props.accessibilityLabel).toBe("910 de 1.000 caracteres");
  });

  it("excedeu: '1.020/1.000' com ícone, a frase, Enviar desligado e o texto inteiro", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("a".repeat(1020));
    expect(screen.getByText("1.020/1.000")).toBeTruthy();
    expect(screen.getByText("Passou do limite em 20 caracteres.")).toBeTruthy();
    expect(within(screen.getByTestId("contador")).getByText("[info-outline]", { includeHiddenElements: true })).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    expect(campo()).toHaveLength(1020); // nada é cortado em silêncio
    expect(anunciou("Passou do limite em 20 caracteres")).toBe(true);
    await digitar("a".repeat(1000));
    expect(desligado("enviar")).toBe(false);
    expect(screen.queryByTestId("excesso")).toBeNull();
  });
});

describe("folha de escolha do período", () => {
  it("'Já enviados' em cima e 'Últimas 12 semanas' embaixo; 12 linhas; 'Enviado' por cruzamento da chave; 'Selecionado' com palavra", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    const folha = await screen.findByTestId("folha-periodo");
    const tudo = JSON.stringify(screen.toJSON());
    expect(tudo.indexOf("JÁ ENVIADOS")).toBeGreaterThan(-1);
    expect(tudo.indexOf("JÁ ENVIADOS")).toBeLessThan(tudo.indexOf("ÚLTIMAS 12 SEMANAS"));
    expect(within(folha).getAllByRole("radio").filter((r) => String(r.props.testID).startsWith("periodo-recente"))).toHaveLength(12);
    expect(within(screen.getByTestId("periodo-enviado-2026-11-30")).getByText("Enviado")).toBeTruthy();
    expect(within(screen.getByTestId("periodo-recente-2026-11-30")).getByText("Enviado")).toBeTruthy(); // dentro da janela e com texto: nas duas seções
    expect(within(screen.getByTestId("periodo-enviado-2025-11-17")).getByText("Semana de 17/11/25 a 23/11/25")).toBeTruthy();
    expect(within(screen.getByTestId("periodo-recente-2026-12-07")).queryByText("Enviado")).toBeNull();
    expect(within(screen.getByTestId("periodo-recente-2026-12-07")).getByText("Selecionado")).toBeTruthy();
    expect(screen.getByTestId("periodo-enviado-2025-11-17").props.accessibilityLabel).toBe("Semana de 17/11/25 a 23/11/25, enviado");
    expect(screen.getByTestId("periodo-enviado-2026-11-30").props.accessibilityLabel).toBe("Semana de 30/11 a 06/12, enviado");
    expect(screen.getByTestId("periodo-recente-2026-12-07").props.accessibilityLabel).toBe("Semana de 07/12 a 13/12, selecionado");
  });

  it("quinzena: a folha lista só quinzenas e a que cruza o ano leva o ano nas duas pontas", async () => {
    const { f } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    expect(await screen.findByText("Quinzena de 29/12/25 a 11/01/26")).toBeTruthy();
    expect(screen.queryByText(/^Semana de/)).toBeNull();
  });

  it("sem nenhum texto enviado: a seção 'Já enviados' não aparece", async () => {
    const { f } = novaFalsa();
    await abrir(f, "semana", 102);
    await pronto();
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    await screen.findByTestId("folha-periodo");
    expect(screen.queryByText("JÁ ENVIADOS")).toBeNull();
    expect(screen.getByText("ÚLTIMAS 12 SEMANAS")).toBeTruthy();
  });

  it("Fechar fecha a folha sem trocar nada", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    await fireEvent.press(await screen.findByTestId("fechar-folha"));
    expect(screen.queryByTestId("folha-periodo")).toBeNull();
    expect(urls(f)).toHaveLength(1);
  });

  it("escolher recarrega com periodo_inicio, mostra 'Carregando...' com o aviso visível, anuncia a troca e mostra o resumo novo", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    const base = f.getMockImplementation()!;
    let solta: () => void = () => {};
    f.mockImplementation((i: RequestInfo | URL, init?: RequestInit) => new Promise<Response>((res) => (solta = () => res(base(i, init) as unknown as Response))));
    await escolher("recente", "2026-11-23");
    expect(screen.getByText("Carregando...")).toBeTruthy();
    expect(screen.getByText(AVISO_NOMES_PERIODO)).toBeTruthy();
    expect(screen.queryByTestId("resumo-periodo")).toBeNull(); // nada do período anterior
    expect(screen.getByTestId("texto-periodo").props.children).toBe("Semana de 23/11 a 29/11");
    await act(async () => solta());
    await waitFor(() => expect(screen.getByText("Sem treinos nesta semana.")).toBeTruthy());
    expect(urls(f).at(-1)).toBe("GET ?escopo=semana&periodo_inicio=2026-11-23");
    expect(anunciou("Semana de 23/11 a 29/11 carregada")).toBe(true);
  });

  it("falha ao trocar: o erro aparece, o botão do período continua e o foco não se perde", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    f.mockImplementation(async () => resposta(500, { detail: "x" }));
    await escolher("recente", "2026-11-30");
    expect(await screen.findByText(TEXTOS_PERIODO.erroCarregar)).toBeTruthy();
    expect(screen.getByTestId("botao-periodo").props.accessibilityState.disabled).toBe(false);
    expect(anunciou(TEXTOS_PERIODO.erroCarregar)).toBe(true);
  });

  it("trocar com texto novo: diálogo 'Trocar de período sem enviar?'; 'Continuar escrevendo' mantém", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("Texto novo que ainda não foi enviado.");
    await escolher("recente", "2026-11-30");
    expect(await screen.findByText("Trocar de período sem enviar?")).toBeTruthy();
    expect(screen.getByText("Seu texto será perdido.")).toBeTruthy();
    await fireEvent.press(screen.getByText("Continuar escrevendo"));
    expect(campo()).toBe("Texto novo que ainda não foi enviado.");
    expect(urls(f)).toHaveLength(1);
  });

  it("trocar com texto novo e confirmar 'Trocar': o texto é descartado e o outro período carrega", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await digitar("Texto novo que ainda não foi enviado.");
    await escolher("recente", "2026-11-30");
    await fireEvent.press(await screen.findByText("Trocar"));
    await waitFor(() => expect(campo()).toBe("Texto de exemplo do professor sobre o período."));
    expect(p.aoMudarPendencia).toHaveBeenLastCalledWith(false);
  });

  it("trocar sem texto novo troca direto, sem diálogo", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-11-30");
    await waitFor(() => expect(screen.getByText("Semana de 30/11 a 06/12")).toBeTruthy());
    expect(screen.queryByText("Trocar de período sem enviar?")).toBeNull();
  });
});

describe("fora da janela (texto antigo)", () => {
  it("abre com o texto, sem rascunho, com a linha fixa; pode editar e apagar sem prazo", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await escolher("enviado", "2025-11-17");
    await waitFor(() => expect(screen.getByText("Período com mais de 12 semanas: só é possível editar ou apagar.")).toBeTruthy());
    expect(campo()).toBe("Texto de exemplo do professor sobre o período.");
    expect(screen.queryByTestId("usar-rascunho")).toBeNull();
    expect(screen.getByText("Você enviou este feedback em 25/11.")).toBeTruthy();
    await digitar("Texto antigo, revisto.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalledWith("Feedback atualizado para Ana."));
    expect(corpoDe(f, "PUT")).toEqual({ escopo: "semana", periodo_inicio: "2025-11-17", texto: "Texto antigo, revisto." });
  });

  it("apagar fora da janela: confirma, DELETE com o período na consulta e volta à ficha com 'Feedback apagado.'", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await escolher("enviado", "2025-11-17");
    await fireEvent.press(await screen.findByTestId("apagar-feedback"));
    expect(await screen.findByText("Apagar este feedback?")).toBeTruthy();
    expect(screen.getByText("Ana deixa de ver o texto.")).toBeTruthy();
    await fireEvent.press(screen.getByText("Apagar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalledWith("Feedback apagado."));
    expect(urls(f).at(-1)).toBe("DELETE ?escopo=semana&periodo_inicio=2025-11-17");
  });

  it("depois de apagado, o período não está mais em 'Já enviados' e a API recusa texto novo (422 periodo_invalido)", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await escolher("enviado", "2025-11-17");
    await fireEvent.press(await screen.findByTestId("apagar-feedback"));
    await fireEvent.press(await screen.findByText("Apagar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalled());
    await screen.unmount();
    await abrir(f);
    await pronto();
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    await screen.findByTestId("folha-periodo");
    expect(screen.queryByTestId("periodo-enviado-2025-11-17")).toBeNull();
    const r = await f("http://api.teste/professores/1/alunos/101/feedbacks", { method: "PUT", body: JSON.stringify({ escopo: "semana", periodo_inicio: "2025-11-17", texto: "novo" }) });
    expect(r.status).toBe(422);
  });

  it("quinzena que cruza o ano: o texto do período cabe e pode quebrar (sem numberOfLines)", async () => {
    const { f } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    await escolher("enviado", "2025-12-29");
    await waitFor(() => expect(screen.getByTestId("texto-periodo").props.children).toBe("Quinzena de 29/12/25 a 11/01/26"));
    expect(screen.getByTestId("texto-periodo").props.numberOfLines).toBeUndefined();
    expect(screen.getByTestId("botao-periodo").props.accessibilityLabel).toBe("Quinzena de 29/12/25 a 11/01/26, trocar período");
  });
});

describe("enviar, editar e apagar", () => {
  it("enviar: PUT com escopo e periodo_inicio; volta à ficha com 'Feedback enviado para Ana.'", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await digitar("  Boa semana, com a carga no previsto.  ");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalledWith("Feedback enviado para Ana."));
    expect(corpoDe(f, "PUT")).toEqual({ escopo: "semana", periodo_inicio: "2026-12-07", texto: "Boa semana, com a carga no previsto." });
    expect(anunciou("Feedback enviado para Ana.")).toBe(true);
  });

  it("na quinzena o PUT leva escopo quinzena", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f, "quinzena");
    await pronto();
    await digitar("Boa quinzena.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalled());
    expect(corpoDe(f, "PUT")).toMatchObject({ escopo: "quinzena", periodo_inicio: "2026-11-30" });
  });

  it("já existe: texto atual, 'Salvar alterações' desligado até mudar, linha do envio sob o contador, 'Apagar feedback'", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-11-30");
    await waitFor(() => expect(campo()).toBe("Texto de exemplo do professor sobre o período."));
    expect(screen.getByText("Salvar alterações")).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    expect(screen.getByTestId("enviado-em").props.children).toBe("Você enviou este feedback em 25/11.");
    expect(screen.getByTestId("apagar-feedback")).toBeTruthy();
    await digitar("Texto revisto.");
    expect(desligado("enviar")).toBe(false);
  });

  it("enviar em andamento: botão 'Enviando...' desligado e campo travado", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("Texto.");
    f.mockImplementation(() => new Promise<Response>(() => {}));
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(screen.getByText("Enviando...")).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    expect(screen.getByTestId("campo-feedback").props.editable).toBe(false);
  });

  it("erro do servidor ao enviar: faixa de erro e o texto fica", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-10-19"); // o PUT dá 500
    await waitFor(() => expect(screen.getByText("Semana de 19/10 a 25/10")).toBeTruthy());
    await digitar("Texto que fica.");
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(await screen.findByText(TEXTOS_PERIODO.erroEnviar)).toBeTruthy();
    expect(campo()).toBe("Texto que fica.");
  });

  it("sem internet ao enviar: faixa própria e o texto fica", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("Texto que fica.");
    f.mockImplementation(async () => {
      throw new TypeError("rede");
    });
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(await screen.findByText(TEXTOS_PERIODO.semInternet)).toBeTruthy();
    expect(campo()).toBe("Texto que fica.");
  });

  it("422 periodo_invalido (a janela andou): faixa, o texto fica e o botão do período em destaque", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-10-12"); // a API falsa recusa o PUT deste período
    await waitFor(() => expect(screen.getByText("Semana de 12/10 a 18/10")).toBeTruthy());
    await digitar("Texto que fica.");
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(await screen.findByText(TEXTOS_PERIODO.periodoInvalido)).toBeTruthy();
    expect(campo()).toBe("Texto que fica.");
    expect(StyleSheet.flatten(screen.getByTestId("botao-periodo").props.style).borderColor).toBe("#B3261E");
    await digitar("Texto que fica, editado.");
    expect(screen.queryByText(TEXTOS_PERIODO.periodoInvalido)).toBeNull();
  });

  it.each([
    ["texto_longo", TEXTOS_PERIODO.textoLongo],
    ["texto_vazio", TEXTOS_PERIODO.textoVazio],
    ["alvo_invalido", TEXTOS_PERIODO.textoRecusado],
  ])("422 %s (reserva): faixa própria e o texto fica", async (codigo, frase) => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("Texto que fica.");
    const base = f.getMockImplementation()!;
    f.mockImplementation(async (i: RequestInfo | URL, init?: RequestInit) => (init?.method === "PUT" ? resposta(422, { detail: [{ loc: [], msg: "x", type: codigo }] }) : base(i, init)));
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(await screen.findByText(frase)).toBeTruthy();
    expect(campo()).toBe("Texto que fica.");
  });

  it("erro ao apagar: faixa de erro e o texto continua", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-11-30");
    await waitFor(() => expect(screen.getByTestId("apagar-feedback")).toBeTruthy());
    f.mockImplementation(async () => resposta(500, { detail: "x" }));
    await fireEvent.press(screen.getByTestId("apagar-feedback"));
    await fireEvent.press(await screen.findByText("Apagar"));
    expect(await screen.findByText(TEXTOS_PERIODO.erroApagar)).toBeTruthy();
    expect(campo()).toBe("Texto de exemplo do professor sobre o período.");
  });

  it("o diálogo de apagar tem 'Manter' em foco: 'Manter' não apaga", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-11-30");
    await fireEvent.press(await screen.findByTestId("apagar-feedback"));
    await fireEvent.press(await screen.findByText("Manter"));
    expect(urls(f).some((u) => u.startsWith("DELETE"))).toBe(false);
  });

  it("o texto do professor nunca vai ao endereço", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await digitar("TEXTO-SECRETO-SINTETICO");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalled());
    expect(f.mock.calls.map((c) => String(c[0])).join(" ")).not.toContain("SECRETO");
  });

  it("sair com texto novo: diálogo 'Sair sem enviar?'; sem texto novo, volta direto", async () => {
    const { f } = novaFalsa();
    const p = await abrir(f);
    await pronto();
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(p.aoVoltar).toHaveBeenCalledTimes(1);
    await digitar("Algo novo.");
    expect(p.aoMudarPendencia).toHaveBeenLastCalledWith(true);
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(await screen.findByText("Sair sem enviar?")).toBeTruthy();
    expect(p.aoVoltar).toHaveBeenCalledTimes(1);
  });
});

describe("rascunho da IA de período", () => {
  it("só no toque: POST com o período; o texto vai ao campo com a linha 'revise antes de enviar', que some ao editar", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(urls(f).some((u) => u.startsWith("POST"))).toBe(false);
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    await waitFor(() => expect(campo()).toContain("Período de exemplo concluído"));
    expect(corpoDe(f, "POST")).toEqual({ escopo: "semana", periodo_inicio: "2026-12-07" });
    expect(screen.getByText(TEXTOS_PERIODO.rascunho)).toBeTruthy();
    await digitar(`${campo()} Ajustado.`);
    expect(screen.queryByTestId("linha-rascunho")).toBeNull();
  });

  it("com texto no campo, pergunta antes de substituir; 'Manter o meu' não troca", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await digitar("Meu texto.");
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText("Substituir o que você escreveu pelo rascunho da IA?")).toBeTruthy();
    await fireEvent.press(screen.getByText("Manter o meu"));
    expect(campo()).toBe("Meu texto.");
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    await fireEvent.press(await screen.findByText("Substituir"));
    expect(campo()).toContain("Período de exemplo concluído");
  });

  it("rascunho_disponivel = false: o botão não aparece (sem treinos e fora da janela)", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("enviado", "2025-11-17");
    await waitFor(() => expect(screen.queryByTestId("usar-rascunho")).toBeNull());
  });

  it("recusado: faixa neutra com a mensagem da API e o campo intacto", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-10-26");
    await waitFor(() => expect(screen.getByText("Semana de 26/10 a 01/11")).toBeTruthy());
    await digitar("Meu texto.");
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText(TEXTOS_PERIODO.rascunhoRecusado)).toBeTruthy();
    expect(campo()).toBe("Meu texto.");
  });

  it("429: faixa neutra com o espere_texto da API e botão desligado", async () => {
    const { f, falsa } = novaFalsa();
    await abrir(f, "semana", 104);
    await pronto();
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText(`Muitos rascunhos agora. ${falsa.FRASES.ESPERE_TEXTO_MAXIMO}`)).toBeTruthy();
    expect(desligado("usar-rascunho")).toBe(true);
  });

  it("422 periodo_sem_treino: faixa neutra, recarrega o período e o que foi digitado fica", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    await escolher("recente", "2026-10-05");
    await waitFor(() => expect(screen.getByText("Semana de 05/10 a 11/10")).toBeTruthy());
    await digitar("Meu texto.");
    const antes = urls(f).length;
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText(TEXTOS_PERIODO.rascunhoSemTreino)).toBeTruthy();
    await waitFor(() => expect(urls(f).length).toBeGreaterThan(antes + 1)); // o POST e o GET que recarrega
    expect(campo()).toBe("Meu texto.");
  });

  it("sem internet no rascunho: faixa neutra", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    f.mockImplementation(async () => {
      throw new TypeError("rede");
    });
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText(TEXTOS_PERIODO.semInternet)).toBeTruthy();
  });

  it("sem exemplos: a linha da API sob o campo", async () => {
    const { f, falsa } = novaFalsa();
    await abrir(f, "semana", 102);
    await pronto();
    expect(screen.getByTestId("sem-exemplos").props.children).toBe(falsa.FRASES.SEM_EXEMPLOS);
  });

  it("o rascunho que chega atrasado não cai em outro período", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    const base = f.getMockImplementation()!;
    let soltaPost: () => void = () => {};
    f.mockImplementation((i: RequestInfo | URL, init?: RequestInit) =>
      init?.method === "POST" ? new Promise<Response>((res) => (soltaPost = () => res(base(i, init) as unknown as Response))) : base(i, init),
    );
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    await escolher("recente", "2026-11-30");
    await waitFor(() => expect(screen.getByText("Semana de 30/11 a 06/12")).toBeTruthy());
    await act(async () => soltaPost());
    expect(campo()).not.toContain("Período de exemplo concluído");
  });
});

describe('cartão "Da IA"', () => {
  it("recolhido por padrão; Mostrar/Ocultar; texto e rodapé da API; sem botão de copiar nem de usar", async () => {
    const { f, falsa } = novaFalsa();
    await abrir(f);
    await pronto();
    const alternar = screen.getByTestId("da-ia-alternar");
    expect(screen.queryByTestId("texto-da-ia")).toBeNull();
    expect(screen.getByText("Mostrar")).toBeTruthy();
    expect(alternar.props.accessibilityLabel).toBe("Gerado pela IA, recolhido");
    expect(screen.getByText("DA IA")).toBeTruthy();
    await fireEvent.press(alternar);
    expect(screen.getByTestId("texto-da-ia").props.children).toContain("Texto de exemplo gerado pela IA");
    expect(screen.getByText(falsa.FRASES.RODAPE_PROFESSOR)).toBeTruthy();
    expect(screen.getByText("Ocultar")).toBeTruthy();
    expect(screen.getByTestId("da-ia-alternar").props.accessibilityLabel).toBe("Gerado pela IA, expandido");
    expect(screen.queryByText(/copiar|usar este texto/i)).toBeNull();
    expect(campo()).toBe(""); // o texto do aluno não vai ao campo
  });

  it("some quando o período muda e a API manda null", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(screen.getByTestId("cartao-da-ia")).toBeTruthy();
    await escolher("recente", "2026-11-30");
    await waitFor(() => expect(screen.getByText("Semana de 30/11 a 06/12")).toBeTruthy());
    expect(screen.queryByTestId("cartao-da-ia")).toBeNull();
  });

  it("sem a marca origem_texto = 'ia' o texto não aparece", async () => {
    const { f } = novaFalsa();
    const base = f.getMockImplementation()!;
    f.mockImplementation(async (i: RequestInfo | URL, init?: RequestInit) => {
      const d = await (await base(i, init)).json();
      return resposta(200, { ...d, feedback_ia: { ...d.feedback_ia, origem_texto: null } });
    });
    await abrir(f);
    await pronto();
    expect(screen.queryByTestId("cartao-da-ia")).toBeNull();
  });

  it("aluno sem o da IA: nenhuma linha de explicação", async () => {
    const { f } = novaFalsa();
    await abrir(f, "semana", 102);
    await pronto();
    expect(screen.queryByText(/ainda não gerou|não pediu/i)).toBeNull();
  });
});

describe("papel e textos fixos", () => {
  it("os textos fixos novos do professor não usam segunda pessoa", () => {
    const novos = [
      TEXTOS_PERIODO.foraDaJanela,
      TEXTOS_PERIODO.periodoInvalido,
      TEXTOS_PERIODO.textoLongo,
      TEXTOS_PERIODO.textoVazio,
      TEXTOS_PERIODO.erroCarregar,
      "Ana lê este texto no resumo da semana.",
      "Passou do limite em 20 caracteres.",
      "Escolher período",
      "Comenta o que já aconteceu.",
    ];
    for (const t of novos) expect([t, /\b(você|voce|vocês|seu|sua|seus|suas|teu|tua)\b/i.test(t)]).toEqual([t, false]);
  });

  it("o texto do período e os rótulos aceitam fonte grande: nenhum numberOfLines na tela inteira", async () => {
    const { f } = novaFalsa();
    await abrir(f, "quinzena");
    await pronto();
    expect(JSON.stringify(screen.toJSON())).not.toContain("numberOfLines");
  });

  it("alvos de toque: botões e linhas com 48 de altura mínima", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    for (const id of ["botao-periodo", "enviar", "usar-rascunho", "da-ia-alternar"]) {
      expect([id, StyleSheet.flatten(screen.getByTestId(id).props.style).minHeight]).toEqual([id, 48]);
    }
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    const linha = await screen.findByTestId("periodo-recente-2026-12-07");
    expect(StyleSheet.flatten(linha.props.style).minHeight).toBe(56);
  });

  it("a ordem de leitura: título, período, aviso de nomes, resumo, Da IA, etiqueta, campo, contador, rascunho, Enviar, rodapé", async () => {
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    const tudo = JSON.stringify(screen.toJSON());
    const ordem = ["Feedback da semana", "botao-periodo", "aviso-nomes", "resumo-periodo", "cartao-da-ia", "Seu feedback para Ana", "campo-feedback", "contador", "usar-rascunho", "\"enviar\"", "lê este texto no resumo"].map((t) => tudo.indexOf(t));
    expect(ordem.every((n) => n > -1)).toBe(true);
    expect([...ordem].sort((a, b) => a - b)).toEqual(ordem);
  });
});

describe("ajustes da tela viva (design-ok da Lia, #863)", () => {
  const comFonte = (fontScale: number) => {
    jest.spyOn(Dimensions, "get").mockImplementation(() => ({ width: 360, height: 780, scale: 2, fontScale }) as ReturnType<typeof Dimensions.get>);
  };

  it("429: o botão do rascunho tem a aparência de desligado, não só a semântica", async () => {
    const { f } = novaFalsa();
    await abrir(f, "semana", 104);
    await pronto();
    const ativo = StyleSheet.flatten(screen.getByTestId("usar-rascunho").props.style);
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    await screen.findByText(/Muitos rascunhos agora/);
    const desligadoAgora = StyleSheet.flatten(screen.getByTestId("usar-rascunho").props.style);
    expect(desligadoAgora.backgroundColor).not.toBe(ativo.backgroundColor);
    expect(desligadoAgora.borderWidth).toBeUndefined();
    expect(StyleSheet.flatten(screen.getByText("Usar rascunho da IA").props.style).color).toMatch(/^#(9A9890|5E656A)$/);
  });

  it("fonte normal: o aviso de nomes fica preso no alto e os botões do diálogo ficam lado a lado", async () => {
    comFonte(1); // o ambiente do jest já vem com fontScale 2
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(screen.getByTestId("tela-feedback-periodo").props.stickyHeaderIndices).toEqual([1]);
    await digitar("Texto novo.");
    await fireEvent.press(screen.getByTestId("voltar"));
    await screen.findByText("Sair sem enviar?");
    expect(StyleSheet.flatten(screen.getByTestId("manter").parent!.props.style).flexDirection).toBe("row");
  });

  it("fonte a 2x: o aviso rola junto e os botões do diálogo empilham (sair e trocar de período)", async () => {
    comFonte(2);
    const { f } = novaFalsa();
    await abrir(f);
    await pronto();
    expect(screen.getByTestId("tela-feedback-periodo").props.stickyHeaderIndices).toEqual([]);
    expect(screen.getByText(AVISO_NOMES_PERIODO)).toBeTruthy();
    await digitar("Texto novo.");
    await fireEvent.press(screen.getByTestId("voltar"));
    await screen.findByText("Sair sem enviar?");
    expect(StyleSheet.flatten(screen.getByTestId("manter").parent!.props.style).flexDirection).toBe("column");
    expect(StyleSheet.flatten(screen.getByTestId("manter").props.style).alignSelf).toBe("stretch");
    await fireEvent.press(screen.getByText("Continuar escrevendo"));
    await escolher("recente", "2026-11-30");
    await screen.findByText("Trocar de período sem enviar?");
    expect(StyleSheet.flatten(screen.getByTestId("manter").parent!.props.style).flexDirection).toBe("column");
  });
});
