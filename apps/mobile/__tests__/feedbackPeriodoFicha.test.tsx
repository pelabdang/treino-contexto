// Feedback de semana e quinzena (#773): entradas na ficha, rotas, papel, contrato da chamada e tamanho das frases prontas (spec Parte 4). Dado sintético.
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";
import { TelaFicha } from "../src/componentes/TelaFicha";
import { TEXTOS_PERIODO } from "../src/componentes/TelaFeedbackPeriodo";
import { baseFeedbacks } from "../src/feedbackProfessor/api";
import { tirarAvisoDeFeedback } from "../src/feedbackProfessor/aviso";
import { apagarPeriodo, buscarTelaPeriodo, enviarPeriodo, milhar, pedirRascunhoPeriodo } from "../src/feedbackProfessor/periodo";
import { caminhoDoPapel } from "../src/sessao/destino";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

let mockParams: Record<string, string> = {};
jest.mock("expo-router", () => ({
  useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
  useLocalSearchParams: () => mockParams,
  router: { canGoBack: jest.fn(() => false), back: jest.fn(), replace: jest.fn(), push: jest.fn() },
  Stack: { Screen: () => null },
  Redirect: ({ href }: { href: string }) => {
    const { Text } = require("react-native");
    return <Text testID="redireciona">{href}</Text>;
  },
}));
import { router as mockRouter } from "expo-router";

import Ficha from "../src/app/(app)/alunos/[atletaId]/index";
import FeedbackDoPeriodo from "../src/app/(app)/alunos/[atletaId]/feedback/[periodo]";

const falsa = require("../scripts/api-falsa-feedback-professor.js");

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const RESUMO = (extra = {}) => ({
  atleta_id: 101, nome: "Ana Modelo", conectado_texto: "Conectado desde 10/11/26", periodo_texto: "Últimos 14 dias", sem_treinos: false, sem_treinos_texto: null, ultimo_treino_texto: null,
  carga: { atleta_id: 101, dias: [] }, recuperacao: { estado: "sem_dados", motivo_texto: "x", noites: [] }, checkins_recentes: [], ...extra,
});
const ficha = (resumo: object, extra = {}) => {
  const f = jest.fn(async () => resposta(200, resumo)) as unknown as typeof fetch;
  return <TelaFicha apiUrl="http://api.teste" professorId={1} atletaId={101} fetchFn={f} aoVoltar={jest.fn()} aoAbrirTreino={jest.fn()} aoDesfeita={jest.fn()} {...extra} />;
};
const sessao = () => criarSessaoFalsa(dentroProfessor(3));
const original = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = original;
  tirarAvisoDeFeedback();
  jest.clearAllMocks();
});

describe("ficha: entradas do feedback de período", () => {
  it("dois botões no fim do Resumo, depois dos check-ins, com o rótulo falado da spec e sem estado", async () => {
    const aoEscrever = jest.fn();
    await render(ficha(RESUMO(), { aoEscreverFeedback: aoEscrever }));
    await screen.findByText("Ana Modelo");
    expect(screen.getByText("FEEDBACK PARA O PERÍODO")).toBeTruthy();
    expect(screen.getByText("Comenta o que já aconteceu.")).toBeTruthy();
    expect(screen.getByTestId("feedback-semana").props.accessibilityLabel).toBe("Feedback da semana, abre a tela de escrever o feedback da semana");
    expect(screen.getByTestId("feedback-quinzena").props.accessibilityLabel).toBe("Feedback da quinzena, abre a tela de escrever o feedback da quinzena");
    expect(screen.queryByText(/enviado|pendente/i)).toBeNull(); // a API não manda estado na ficha e o app não o inventa
    const tudo = JSON.stringify(screen.toJSON());
    expect(tudo.indexOf("Check-ins recentes")).toBeLessThan(tudo.indexOf("FEEDBACK PARA O PERÍODO"));
    await fireEvent.press(screen.getByTestId("feedback-semana"));
    await fireEvent.press(screen.getByTestId("feedback-quinzena"));
    expect(aoEscrever.mock.calls).toEqual([["semana"], ["quinzena"]]);
  });

  it("sem treinos nas últimas semanas os botões continuam (o professor pode escrever à mão)", async () => {
    await render(ficha(RESUMO({ sem_treinos: true, sem_treinos_texto: "Sem treino em 14 dias." }), { aoEscreverFeedback: jest.fn() }));
    expect(await screen.findByText("Sem treino em 14 dias.")).toBeTruthy();
    expect(screen.getByTestId("feedback-semana")).toBeTruthy();
    expect(screen.getByTestId("feedback-quinzena")).toBeTruthy();
  });

  it("só no Resumo: nas outras seções não aparecem; sem a função, nenhum botão", async () => {
    await render(ficha(RESUMO(), { aoEscreverFeedback: jest.fn() }));
    await screen.findByText("Ana Modelo");
    await fireEvent.press(screen.getByTestId("secao-treinos"));
    expect(screen.queryByTestId("feedback-semana")).toBeNull();
    await screen.unmount();
    await render(ficha(RESUMO()));
    await screen.findByText("Ana Modelo");
    expect(screen.queryByTestId("feedback-semana")).toBeNull();
  });

  it("a faixa 'Feedback enviado para Ana.' que a tela de escrever deixou aparece na ficha", async () => {
    await render(ficha(RESUMO(), { aviso: "Feedback enviado para Ana." }));
    expect(await screen.findByText("Feedback enviado para Ana.")).toBeTruthy();
  });
});

describe("rotas", () => {
  it("a rota da ficha abre /alunos/<id>/feedback/<semana|quinzena>, só com id e escopo no endereço", async () => {
    mockParams = { atletaId: "101" };
    globalThis.fetch = jest.fn(async () => resposta(200, RESUMO())) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Ficha /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("feedback-semana"));
    await fireEvent.press(screen.getByTestId("feedback-quinzena"));
    expect(mockRouter.push).toHaveBeenNthCalledWith(1, "/alunos/101/feedback/semana");
    expect(mockRouter.push).toHaveBeenNthCalledWith(2, "/alunos/101/feedback/quinzena");
  });

  it("outro valor de período (o mensal está fora) volta à ficha", async () => {
    mockParams = { atletaId: "101", periodo: "mes" };
    await render(<ComSessao sessao={sessao()}><FeedbackDoPeriodo /></ComSessao>);
    expect(screen.getByTestId("redireciona").props.children).toBe("/alunos/101");
  });

  it("enviar pela rota usa o professor da sessão, o período padrão, e volta à ficha deixando o aviso", async () => {
    mockParams = { atletaId: "101", periodo: "semana" };
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, { aluno_nome: "Ana Modelo", alvo_texto: "Semana de 07/12 a 13/12", periodo_inicio: "2026-12-07", limite_caracteres: 1000, feedback_professor: [], periodos: [], periodos_enviados: [] }));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><FeedbackDoPeriodo /></ComSessao>);
    await fireEvent.changeText(await screen.findByTestId("campo-feedback"), "Boa semana.");
    f.mockImplementation(async () => resposta(200, { texto: "Boa semana." }));
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(mockRouter.replace).toHaveBeenCalledWith("/alunos/101"));
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/alunos/101/feedbacks?escopo=semana");
    expect(tirarAvisoDeFeedback()).toBe("Feedback enviado para Ana.");
  });

  it("as rotas de período são só do professor", () => {
    for (const c of ["/alunos/101/feedback/semana", "/alunos/101/feedback/quinzena"]) {
      expect(caminhoDoPapel("professor", c)).toBe(true);
      expect(caminhoDoPapel("atleta", c)).toBe(false);
    }
  });
});

describe("chamadas de período (contrato do adendo 25)", () => {
  const chamadas = () => {
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, {}));
    return { f, o: { baseUrl: "http://api.teste", fetch: f as unknown as typeof fetch } };
  };
  it("GET sem periodo_inicio pede o último fechado; com ele, vai na consulta", async () => {
    const { f, o } = chamadas();
    await buscarTelaPeriodo(1, 101, { escopo: "semana" }, o);
    await buscarTelaPeriodo(1, 101, { escopo: "quinzena", periodoInicio: "2026-11-30" }, o);
    expect(f.mock.calls.map((c) => String(c[0]))).toEqual([
      `http://api.teste${baseFeedbacks(1, 101)}?escopo=semana`,
      `http://api.teste${baseFeedbacks(1, 101)}?escopo=quinzena&periodo_inicio=2026-11-30`,
    ]);
  });
  it("PUT e POST levam escopo e periodo_inicio no corpo; DELETE, na consulta", async () => {
    const { f, o } = chamadas();
    await enviarPeriodo(1, 101, { escopo: "semana", periodoInicio: "2026-12-07" }, "Texto.", o);
    await pedirRascunhoPeriodo(1, 101, { escopo: "quinzena", periodoInicio: "2026-11-30" }, o);
    await apagarPeriodo(1, 101, { escopo: "semana", periodoInicio: "2025-11-17" }, o);
    const [put, post, del] = f.mock.calls as [string, RequestInit][];
    expect([put[1].method, JSON.parse(String(put[1].body))]).toEqual(["PUT", { escopo: "semana", periodo_inicio: "2026-12-07", texto: "Texto." }]);
    expect([post[1].method, String(post[0]).endsWith("/feedbacks/rascunho"), JSON.parse(String(post[1].body))]).toEqual(["POST", true, { escopo: "quinzena", periodo_inicio: "2026-11-30" }]);
    expect([del[1].method, String(del[0]), del[1].body]).toEqual(["DELETE", `http://api.teste${baseFeedbacks(1, 101)}?escopo=semana&periodo_inicio=2025-11-17`, undefined]);
  });
  it("o 422 devolve o código (type) e nunca o texto do erro", async () => {
    const f = jest.fn(async () => resposta(422, { detail: [{ loc: ["body"], msg: "TEXTO-SECRETO-SINTETICO", type: "periodo_invalido" }] }));
    const r = await enviarPeriodo(1, 101, { escopo: "semana", periodoInicio: "2026-12-07" }, "x", { baseUrl: "http://api.teste", fetch: f as unknown as typeof fetch });
    expect(r).toEqual({ ok: false, erro: { tipo: "validacao", codigo: "periodo_invalido" } });
    expect(JSON.stringify(r)).not.toContain("SECRETO");
  });
  it("milhar: separador de ponto, como o resto do app", () => {
    expect([0, 999, 1000, 1020, 12345].map(milhar)).toEqual(["0", "999", "1.000", "1.020", "12.345"]);
  });
});

describe("tamanho das frases prontas (spec, Parte 3 e Parte 4)", () => {
  const { FRASES } = falsa;
  const ate = (maximo: number, frases: string[]) => frases.forEach((f) => expect([f, f.length <= maximo]).toEqual([f, true]));

  it("frases do resumo do período: até 90 caracteres, a mais longa exatamente 90, sem segunda pessoa", () => {
    ate(90, [...FRASES.FRASES_SEMANA, ...FRASES.FRASES_QUINZENA]);
    expect(FRASES.FRASE_MAIS_LONGA).toHaveLength(90);
    for (const f of [...FRASES.FRASES_SEMANA, ...FRASES.FRASES_QUINZENA]) expect(f).not.toMatch(/\b(você|seu|sua|seus|suas)\b/i);
  });

  it("frases da recuperação (#896): vêm depois da dor, na ordem da API, cada uma com até 90 caracteres", () => {
    const rec = { semana: ["Sono: 7 h 3 min", "VFC: 43 ms", "FC de repouso: 60 bpm"], quinzena: ["Sono: 6 h 15 min", "VFC: só 7 de 14"] };
    for (const [escopo, lista] of [["semana", FRASES.FRASES_SEMANA], ["quinzena", FRASES.FRASES_QUINZENA]] as const) {
      const dor = lista.indexOf("O aluno registrou dor em 1 treino.");
      const depois = lista.slice(dor + 1);
      expect(depois).toHaveLength(rec[escopo].length);
      depois.forEach((f: string, n: number) => {
        expect(f.startsWith(rec[escopo][n])).toBe(true);
        expect(f.length).toBeLessThanOrEqual(90);
      });
    }
  });

  it("'Sem treinos nesta semana./quinzena.' com ponto, as frases aprovadas pela Lia", () => {
    expect(FRASES.SEM_TREINOS_TEXTO).toEqual({ semana: "Sem treinos nesta semana.", quinzena: "Sem treinos nesta quinzena." });
  });

  it("periodo_texto: até 32 caracteres; o pior caso (quinzena que cruza o ano) tem 31", () => {
    expect(falsa.periodoTexto("quinzena", "2025-12-29")).toBe("Quinzena de 29/12/25 a 11/01/26");
    expect(falsa.periodoTexto("quinzena", "2025-12-29")).toHaveLength(31);
    expect(falsa.periodoTexto("semana", "2025-11-17")).toBe("Semana de 17/11/25 a 23/11/25");
    expect(falsa.periodoTexto("semana", "2026-12-07")).toBe("Semana de 07/12 a 13/12");
    const { atender } = falsa;
    const lido: any[] = [];
    for (const escopo of ["semana", "quinzena"]) {
      atender({ req: { method: "GET" }, pathname: "/professores/1/alunos/101/feedbacks", searchParams: new URLSearchParams({ escopo }), falar: (_s: number, c: any) => lido.push(c), lerJson: async () => ({}), alunosDe: () => [{ atleta_id: 101, nome: "Ana Modelo" }] });
    }
    for (const d of lido) {
      expect(d.periodos.length).toBeGreaterThan(0);
      ate(32, [...d.periodos, ...d.periodos_enviados].map((p: any) => p.periodo_texto));
      ate(32, [d.alvo_texto]);
    }
  });

  it("textos fixos da tela de período: faixas e linhas até 90 caracteres", () => {
    ate(90, Object.values(TEXTOS_PERIODO));
    ate(44, [FRASES.JA_ENVIADO.enviado_texto]);
  });

  it("a API falsa fala o formato do adendo 25: limite 1000, chaves de período e feedback_ia só pronto", () => {
    const lido: any[] = [];
    falsa.atender({ req: { method: "GET" }, pathname: "/professores/1/alunos/101/feedbacks", searchParams: new URLSearchParams({ escopo: "semana" }), falar: (_s: number, c: any) => lido.push(c), lerJson: async () => ({}), alunosDe: () => [{ atleta_id: 101, nome: "Ana Modelo" }] });
    const d = lido[0];
    expect(d.limite_caracteres).toBe(1000);
    expect(Object.keys(d)).toEqual(expect.arrayContaining(["periodos", "periodos_enviados", "aluno_nome", "alvo_texto", "aviso_nomes", "rascunho_disponivel", "sem_exemplos_texto", "resumo_periodo", "feedback_professor", "feedback_ia"]));
    expect(Array.isArray(d.feedback_professor)).toBe(true);
    expect(d.feedback_ia.estado).toBe("pronto");
    expect(d.feedback_ia.origem_texto).toBe("ia");
  });
});
