// #759 (ADR 0019): cartão do atleta com o feedback do professor em cima e "Gerar feedback da IA" embaixo, um teste por estado.
// Só texto marcador sintético.
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";
import type { Atividade } from "@treino/api-client";

import {
  CartaoFeedbackAluno,
  TEXTO_ERRO,
  TEXTO_INDISPONIVEL,
  TEXTO_RODAPE_IA,
  TEXTO_SEM_INTERNET,
} from "../src/componentes/CartaoFeedbackAluno";
import { TelaTreino } from "../src/componentes/TelaTreino";
import { gerarFeedbackIa, professoresDe, type FeedbackIa, type ResultadoIa } from "../src/feedbackAluno/api";
import { atividadesCheckin } from "../__fixtures__/checkin";

jest.mock("@expo/vector-icons", () => {
  const { Text } = require("react-native");
  return { MaterialIcons: ({ name }: { name: string }) => <Text>{name}</Text> };
});

jest.setTimeout(20000);

const CONVITE = "Peça um feedback da IA sobre este treino.";
const CARLOS = { texto: "Texto do professor.\nOutro parágrafo.", autor_texto: "Carlos Exemplo · 25/11", editado_texto: null };
const MARINA = { texto: "Texto da outra professora.", autor_texto: "Marina Exemplo · 26/11" };
const NAO_PEDIDO: FeedbackIa = { estado: "nao_pedido" };
const PRONTO: FeedbackIa = { estado: "pronto", texto: "Texto da IA.", origem_texto: "ia" };
const ok = (dados: FeedbackIa) => jest.fn(async (): Promise<ResultadoIa> => ({ ok: true, dados }));
const falha = (erro: Extract<ResultadoIa, { ok: false }>["erro"]) => jest.fn(async (): Promise<ResultadoIa> => ({ ok: false, erro }));
const tocar = () => fireEvent.press(screen.getByTestId("gerar-feedback-ia"));

describe("cartão do atleta, um teste por estado", () => {
  it("sem texto de professor e antes do toque: a linha de convite e o botão, sem bloco do professor nem da IA", async () => {
    const gerar = ok(PRONTO);
    await render(<CartaoFeedbackAluno professores={[]} ia={NAO_PEDIDO} gerar={gerar} convite={CONVITE} />);
    expect(screen.getByText(CONVITE)).toBeTruthy();
    expect(screen.getByText("Gerar feedback da IA")).toBeTruthy();
    expect(screen.queryByTestId("bloco-professor")).toBeNull();
    expect(screen.queryByTestId("bloco-ia")).toBeNull();
    expect(gerar).not.toHaveBeenCalled();
  });

  it("professor escreveu: bloco dele como veio, com autor e o botão; sem a linha de convite e sem 'editado'", async () => {
    await render(<CartaoFeedbackAluno professores={[CARLOS]} ia={NAO_PEDIDO} gerar={ok(PRONTO)} convite={CONVITE} />);
    const bloco = within(screen.getByTestId("bloco-professor"));
    expect(bloco.getByText("DO SEU PROFESSOR")).toBeTruthy();
    expect(bloco.getByText(CARLOS.autor_texto)).toBeTruthy();
    expect(bloco.getByText(CARLOS.texto)).toBeTruthy();
    expect(screen.getByTestId("gerar-feedback-ia")).toBeTruthy();
    expect(screen.queryByText(CONVITE)).toBeNull();
    expect(screen.queryByText(/editado em/)).toBeNull();
    expect(screen.queryByText("DA IA")).toBeNull();
  });

  it("IA desatualizada: sem texto antigo, o botão volta", async () => {
    await render(<CartaoFeedbackAluno professores={[]} ia={{ estado: "desatualizado", texto: "Texto velho.", origem_texto: "ia" }} gerar={ok(PRONTO)} convite={CONVITE} />);
    expect(screen.queryByText("Texto velho.")).toBeNull();
    expect(screen.queryByTestId("bloco-ia")).toBeNull();
    expect(screen.getByText("Gerar feedback da IA")).toBeTruthy();
  });

  it("editado: mostra o `editado_texto` pronto da API", async () => {
    await render(<CartaoFeedbackAluno professores={[{ ...CARLOS, editado_texto: "editado em 27/11" }]} ia={NAO_PEDIDO} gerar={ok(PRONTO)} convite={CONVITE} />);
    expect(screen.getByText("editado em 27/11")).toBeTruthy();
  });

  it("dois professores: um bloco para cada um, na ordem da API", async () => {
    await render(<CartaoFeedbackAluno professores={[CARLOS, MARINA]} ia={NAO_PEDIDO} gerar={ok(PRONTO)} convite={CONVITE} />);
    const blocos = screen.getAllByTestId("bloco-professor");
    expect(blocos).toHaveLength(2);
    expect(within(blocos[1]).getByText(MARINA.texto)).toBeTruthy();
  });

  it("gerando: botão 'Gerando...' desligado e um pedido só", async () => {
    let solta: (r: ResultadoIa) => void = () => {};
    const gerar = jest.fn(() => new Promise<ResultadoIa>((r) => (solta = r)));
    await render(<CartaoFeedbackAluno professores={[]} ia={NAO_PEDIDO} gerar={gerar} convite={CONVITE} />);
    await tocar();
    expect(screen.getByText("Gerando...")).toBeTruthy();
    expect(screen.getByTestId("gerar-feedback-ia").props.accessibilityState.disabled).toBe(true);
    await tocar();
    expect(gerar).toHaveBeenCalledTimes(1);
    await waitFor(() => solta({ ok: true, dados: PRONTO }));
  });

  it("pronto depois do toque: o do professor em cima, o da IA com o selo e o rodapé; o botão some", async () => {
    await render(<CartaoFeedbackAluno professores={[CARLOS]} ia={NAO_PEDIDO} gerar={ok(PRONTO)} convite={CONVITE} />);
    await tocar();
    const bloco = await screen.findByTestId("bloco-ia");
    expect(within(bloco).getByText("DA IA")).toBeTruthy();
    expect(within(bloco).getByLabelText("Gerado pela IA")).toBeTruthy();
    expect(within(bloco).getByText("Texto da IA.")).toBeTruthy();
    expect(within(bloco).getByText(TEXTO_RODAPE_IA)).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
    const arvore = JSON.stringify(screen.toJSON());
    expect(arvore.indexOf("DO SEU PROFESSOR")).toBeLessThan(arvore.indexOf("DA IA"));
  });

  it("já pedido antes: o texto vem da leitura, sem botão e sem chamada", async () => {
    const gerar = ok(PRONTO);
    await render(<CartaoFeedbackAluno professores={[]} ia={PRONTO} gerar={gerar} convite={CONVITE} />);
    expect(screen.getByText("Texto da IA.")).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
    expect(screen.queryByText(CONVITE)).toBeNull();
    expect(gerar).not.toHaveBeenCalled();
  });

  it("desatualizado: quando a API deixa de mandar o texto, o texto gerado sai e o botão volta", async () => {
    const gerar = ok(PRONTO);
    const antes: FeedbackIa = { estado: "nao_pedido" };
    const { rerender } = await render(<CartaoFeedbackAluno professores={[]} ia={antes} gerar={gerar} convite={CONVITE} />);
    await tocar();
    await screen.findByTestId("bloco-ia");
    await rerender(<CartaoFeedbackAluno professores={[]} ia={{ estado: "nao_pedido" }} gerar={gerar} convite={CONVITE} />);
    expect(screen.queryByTestId("bloco-ia")).toBeNull();
    expect(screen.getByTestId("gerar-feedback-ia")).toBeTruthy();
  });

  it("texto sem a marca `origem_texto: ia` não é mostrado", async () => {
    await render(<CartaoFeedbackAluno professores={[]} ia={{ estado: "pronto", texto: "Sem marca." }} gerar={ok({ estado: "pronto", texto: "Sem marca." })} convite={CONVITE} />);
    expect(screen.queryByText("Sem marca.")).toBeNull();
    await tocar();
    expect(await screen.findByText(TEXTO_INDISPONIVEL)).toBeTruthy();
    expect(screen.queryByText("Sem marca.")).toBeNull();
  });

  it.each([
    ["com a frase da API", { estado: "indisponivel", mensagem: "Frase vinda da API." } as FeedbackIa, "Frase vinda da API."],
    ["sem frase: a reserva", { estado: "indisponivel" } as FeedbackIa, TEXTO_INDISPONIVEL],
  ])("indisponível %s: faixa neutra e o botão volta", async (_nome, dados, frase) => {
    await render(<CartaoFeedbackAluno professores={[]} ia={NAO_PEDIDO} gerar={ok(dados)} convite={CONVITE} />);
    await tocar();
    expect(await screen.findByTestId("faixa-ia")).toHaveTextContent(new RegExp(frase.replace(/\./g, "\\.")));
    expect(screen.getByTestId("gerar-feedback-ia").props.accessibilityState.disabled).toBe(false);
  });

  it.each([
    ["Tente de novo em 12 minutos.", "Muitos pedidos agora. Tente de novo em 12 minutos."],
    [null, "Muitos pedidos agora."],
  ])("limite (429, espere_texto=%s): faixa e botão desligado", async (espere_texto, frase) => {
    await render(<CartaoFeedbackAluno professores={[]} ia={NAO_PEDIDO} gerar={falha({ tipo: "limite", espere_texto })} convite={CONVITE} />);
    await tocar();
    expect(within(await screen.findByTestId("faixa-limite")).getByText(frase)).toBeTruthy();
    expect(screen.getByTestId("gerar-feedback-ia").props.accessibilityState.disabled).toBe(true);
  });

  it.each([
    ["erro do servidor", { tipo: "http" } as const, TEXTO_ERRO],
    ["sem internet", { tipo: "rede" } as const, TEXTO_SEM_INTERNET],
  ])("%s: faixa de erro e dá para tocar de novo", async (_nome, erro, frase) => {
    const gerar = falha(erro);
    await render(<CartaoFeedbackAluno professores={[CARLOS]} ia={NAO_PEDIDO} gerar={gerar} convite={CONVITE} />);
    await tocar();
    expect(within(await screen.findByTestId("faixa-ia")).getByText(frase)).toBeTruthy();
    await tocar();
    await waitFor(() => expect(gerar).toHaveBeenCalledTimes(2));
  });

  it("não elegível (`feedback_ia: null`): sem botão; com texto do professor, só ele; sem nada, sem cartão", async () => {
    const { rerender } = await render(<CartaoFeedbackAluno professores={[CARLOS]} ia={null} gerar={ok(PRONTO)} convite={CONVITE} />);
    expect(screen.getByTestId("bloco-professor")).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
    await rerender(<CartaoFeedbackAluno professores={[]} ia={null} gerar={ok(PRONTO)} convite={CONVITE} />);
    expect(screen.queryByTestId("cartao-feedback-aluno")).toBeNull();
  });
});

it("professoresDe aceita lista, objeto só ou nada, e ignora item sem texto", () => {
  expect(professoresDe([CARLOS, { texto: "" }])).toEqual([CARLOS]);
  expect(professoresDe(CARLOS)).toEqual([CARLOS]);
  expect(professoresDe(null)).toEqual([]);
  expect(professoresDe(undefined)).toEqual([]);
});

const resposta = (corpo: unknown, status = 200) => ({ ok: status < 300, status, json: async () => corpo }) as Response;

describe("gerarFeedbackIa", () => {
  it("POST na rota do atleta com o alvo, e 429 com espere_texto", async () => {
    const f = jest.fn(async () => resposta({ detail: "limite", espere_texto: "Tente de novo em 12 minutos." }, 429));
    const r = await gerarFeedbackIa(1, { escopo: "treino", atividade_id: 107 }, { baseUrl: "http://api", fetch: f as unknown as typeof fetch });
    expect(r).toEqual({ ok: false, erro: { tipo: "limite", espere_texto: "Tente de novo em 12 minutos." } });
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("http://api/atletas/1/feedback-ia");
    expect(init.method).toBe("POST");
    expect(JSON.parse(String(init.body))).toEqual({ escopo: "treino", atividade_id: 107 });
  });

  it("rede e erro HTTP nunca lançam", async () => {
    const cai = (async () => Promise.reject(new Error("x"))) as unknown as typeof fetch;
    const erro500 = (async () => resposta({}, 500)) as unknown as typeof fetch;
    expect(await gerarFeedbackIa(1, { escopo: "treino", atividade_id: 107 }, { fetch: cai })).toEqual({ ok: false, erro: { tipo: "rede" } });
    expect(await gerarFeedbackIa(1, { escopo: "treino", atividade_id: 107 }, { fetch: erro500 })).toEqual({ ok: false, erro: { tipo: "http" } });
  });
});

describe("na tela do treino", () => {
  const base = atividadesCheckin.comCheckin as Atividade;
  const api = (extra: object) =>
    jest.fn(async (_url: string, init?: RequestInit) => resposta(init?.method === "POST" ? PRONTO : { ...base, ...extra }));

  it("com os campos novos: troca o cartão antigo pelo novo e o toque faz o POST deste treino", async () => {
    const f = api({ feedback_professor: [CARLOS], feedback_ia: NAO_PEDIDO });
    await render(<TelaTreino apiUrl="http://api" atletaId={1} atividadeId={107} fetchFn={f as unknown as typeof fetch} />);
    expect(await screen.findByTestId("cartao-feedback-aluno")).toBeTruthy();
    expect(screen.queryByTestId("cartao-feedback")).toBeNull();
    await tocar();
    expect(await screen.findByText("Texto da IA.")).toBeTruthy();
    const post = f.mock.calls.find((c) => c[1]?.method === "POST")!;
    expect(post[0]).toBe("http://api/atletas/1/feedback-ia");
    expect(JSON.parse(String(post[1]!.body))).toEqual({ escopo: "treino", atividade_id: 107 });
  });

  it("treino sem check-in: o cartão e o botão aparecem, sem a faixa que condiciona o feedback ao check-in", async () => {
    const f = api({ checkin: null, feedback: { estado: "sem_checkin", checkin_aberto: true }, feedback_ia: NAO_PEDIDO });
    await render(<TelaTreino apiUrl="http://api" atletaId={1} atividadeId={101} fetchFn={f as unknown as typeof fetch} aoFazerCheckin={jest.fn()} aoEditarCheckin={jest.fn()} />);
    expect(await screen.findByTestId("gerar-feedback-ia")).toBeTruthy();
    expect(screen.queryByText("Responda o check-in para receber o feedback.")).toBeNull();
  });

  it("API de hoje, sem os campos novos: continua o cartão antigo", async () => {
    const f = api({ feedback: { estado: "pendente" } });
    await render(<TelaTreino apiUrl="http://api" atletaId={1} atividadeId={112} fetchFn={f as unknown as typeof fetch} />);
    expect(await screen.findByTestId("cartao-feedback")).toBeTruthy();
    expect(screen.queryByTestId("cartao-feedback-aluno")).toBeNull();
  });

  it("visto pelo professor (leitura): o cartão do atleta e o botão não aparecem", async () => {
    const leitura = async () => ({ ok: true as const, dados: { ...base, feedback: { estado: "pendente" }, feedback_ia: NAO_PEDIDO } as unknown as Atividade });
    await render(<TelaTreino apiUrl="http://api" atletaId={1} atividadeId={107} leitura={leitura} />);
    await screen.findByText("Treino");
    expect(screen.queryByTestId("cartao-feedback-aluno")).toBeNull();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
  });
});
