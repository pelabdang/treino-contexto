// Feedback do professor na ficha e no treino do aluno, rotas, papel e tamanho das frases prontas (#758). Dado sintético.
import type { Atividade } from "@treino/api-client";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { atividadesCheckin } from "../__fixtures__/checkin";
import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";
import { RODAPE_DA_IA } from "../src/componentes/BlocoDaIAParaProfessor";
import { AVISO_NOMES, TEXTOS } from "../src/componentes/TelaEscreverFeedback";
import { TelaTreino } from "../src/componentes/TelaTreino";
import { LIMITE_ADR } from "../src/feedbackProfessor/api";
import { deixarAvisoDeFeedback, tirarAvisoDeFeedback } from "../src/feedbackProfessor/aviso";
import { buscarTreinoDoAluno } from "../src/ficha/api";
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

import Periodo from "../src/app/(app)/alunos/[atletaId]/feedback/[periodo]";
import Ficha from "../src/app/(app)/alunos/[atletaId]/index";
import TreinoDoAluno from "../src/app/(app)/alunos/[atletaId]/treino/[id]";
import FeedbackDoTreino from "../src/app/(app)/alunos/[atletaId]/treino/[id]/feedback";

const falsa = require("../scripts/api-falsa-feedback-professor.js");

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const base = atividadesCheckin.comCheckin as Atividade;
const IA = { texto: "Texto da IA.", origem_texto: "ia" };
const MEU = { texto: "Texto do professor.", enviado_texto: "Você enviou este feedback em 25/11.", editado_texto: "editado em 26/11" };
const RESUMO = {
  atleta_id: 101, nome: "Ana Modelo", conectado_texto: "Conectado desde 10/11/26", periodo_texto: "Últimos 14 dias", sem_treinos: true, sem_treinos_texto: "Ainda não há treinos.", ultimo_treino_texto: null,
  carga: { atleta_id: 101, dias: [] }, recuperacao: { estado: "sem_dados", motivo_texto: "x", noites: [] }, checkins_recentes: [],
};
const sessao = () => criarSessaoFalsa(dentroProfessor(3));
const original = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = original;
  tirarAvisoDeFeedback();
  jest.clearAllMocks();
});

const treino = (extra: object, aoEscrever = jest.fn()) => {
  const fetchFn = jest.fn(async () => resposta(200, { ...base, ...extra })) as unknown as typeof fetch;
  return <TelaTreino apiUrl="http://api.teste" atletaId={101} atividadeId={21} fetchFn={fetchFn} leitura={(o) => buscarTreinoDoAluno(1, 101, 21, o)} aoEscreverFeedback={aoEscrever} />;
};

describe("treino do aluno, visto pelo professor", () => {
  it("sem feedback: só o botão 'Escrever feedback'", async () => {
    const aoEscrever = jest.fn();
    await render(treino({ feedback_professor: null, feedback_ia: null }, aoEscrever));
    await fireEvent.press(await screen.findByText("Escrever feedback"));
    expect(aoEscrever).toHaveBeenCalled();
    expect(screen.queryByTestId("bloco-da-ia")).toBeNull();
    expect(screen.queryByTestId("feedback-escrito")).toBeNull();
    expect(screen.queryByTestId("cartao-feedback")).toBeNull();
  });

  it("com o do professor e o da IA: o do professor em cima, o outro marcado 'Da IA' e sem segunda pessoa do aluno", async () => {
    await render(treino({ feedback_professor: [MEU], feedback_ia: IA }));
    expect(await screen.findByText("Texto do professor.")).toBeTruthy();
    expect(screen.getByText("editado em 26/11")).toBeTruthy();
    expect(screen.getByText("Editar feedback")).toBeTruthy();
    expect(screen.getByText("Da IA")).toBeTruthy();
    expect(screen.getByText("Texto da IA.")).toBeTruthy();
    expect(screen.getByText(RODAPE_DA_IA)).toBeTruthy();
    const tudo = JSON.stringify(screen.toJSON());
    expect(tudo.indexOf("Texto do professor.")).toBeLessThan(tudo.indexOf("Texto da IA."));
    expect(screen.queryByText(/do seu professor|dos seus dados|seu check-in|o seu normal/i)).toBeNull();
  });

  it("`feedback_professor` em lista: mostra o do professor; IA ainda não pedida não aparece", async () => {
    await render(treino({ feedback_professor: [MEU], feedback_ia: { estado: "nao_pedido" } }));
    expect(await screen.findByText("Texto do professor.")).toBeTruthy();
    expect(screen.queryByTestId("bloco-da-ia")).toBeNull();
    await render(treino({ feedback_professor: [], feedback_ia: null }));
    expect(await screen.findByText("Escrever feedback")).toBeTruthy();
    expect(screen.queryByTestId("feedback-escrito")).toBeNull();
  });

  it("contrato de hoje (sem os campos novos): o cartão Feedback de antes continua, com o botão", async () => {
    await render(treino({}));
    expect(await screen.findByTestId("escrever-feedback")).toBeTruthy();
    expect(screen.queryByTestId("feedback-do-aluno")).toBeNull();
  });

  it.each(["multiesporte_pai", "troca"])("%s não é elegível: sem botão", async (subtipo) => {
    await render(treino({ subtipo, feedback_professor: null, feedback_ia: null }));
    await screen.findByTestId("cartao-checkin-leitura");
    expect(screen.queryByTestId("escrever-feedback")).toBeNull();
  });

  it("o atleta não vê o botão de escrever", async () => {
    const fetchFn = jest.fn(async () => resposta(200, base)) as unknown as typeof fetch;
    await render(<TelaTreino apiUrl="http://api.teste" atletaId={1} atividadeId={21} fetchFn={fetchFn} />);
    await screen.findByText("Treino");
    expect(screen.queryByTestId("escrever-feedback")).toBeNull();
  });
});

describe("rotas", () => {
  it("a ficha tem 'Feedback da semana' e 'da quinzena' no Resumo, e mostra a faixa de quem voltou", async () => {
    mockParams = { atletaId: "101" };
    deixarAvisoDeFeedback("Feedback enviado para Ana.");
    globalThis.fetch = jest.fn(async () => resposta(200, RESUMO)) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Ficha /></ComSessao>);
    await screen.findByText("Ana Modelo");
    expect(screen.getByText("Feedback enviado para Ana.")).toBeTruthy();
    await fireEvent.press(screen.getByText("Feedback da semana"));
    await fireEvent.press(screen.getByText("Feedback da quinzena"));
    expect(mockRouter.push).toHaveBeenNthCalledWith(1, "/alunos/101/feedback/semana");
    expect(mockRouter.push).toHaveBeenNthCalledWith(2, "/alunos/101/feedback/quinzena");
    await fireEvent.press(screen.getByTestId("secao-treinos"));
    expect(screen.queryByTestId("botoes-feedback")).toBeNull();
  });

  it("o treino do aluno abre a rota de escrever, só com ids no endereço", async () => {
    mockParams = { atletaId: "101", id: "21" };
    globalThis.fetch = jest.fn(async () => resposta(200, base)) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><TreinoDoAluno /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("escrever-feedback"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101/treino/21/feedback");
  });

  it("enviar pela rota usa o professor da sessão e volta à origem deixando o aviso", async () => {
    mockParams = { atletaId: "101", id: "21" };
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, falsa.dadosDaTela(3, 101, "Ana Modelo", "treino", 21, null)));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><FeedbackDoTreino /></ComSessao>);
    await fireEvent.changeText(await screen.findByTestId("campo-feedback"), "Bom ritmo.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(mockRouter.replace).toHaveBeenCalledWith("/alunos/101/treino/21"));
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/alunos/101/feedbacks?escopo=treino&atividade_id=21");
    expect(tirarAvisoDeFeedback()).toBe("Feedback enviado para Ana.");
  });

  it("período que não existe (mensal) volta à ficha", async () => {
    mockParams = { atletaId: "101", periodo: "mes" };
    await render(<ComSessao sessao={sessao()}><Periodo /></ComSessao>);
    expect(screen.getByTestId("redireciona").props.children).toBe("/alunos/101");
  });

  it("as rotas de escrever são só do professor", () => {
    for (const c of ["/alunos/101/feedback/semana", "/alunos/101/treino/21/feedback"]) {
      expect(caminhoDoPapel("professor", c)).toBe(true);
      expect(caminhoDoPapel("atleta", c)).toBe(false);
    }
  });
});

describe("tamanho das frases prontas (spec, Parte 3)", () => {
  const { FRASES } = falsa;
  const ate = (maximo: number, frases: string[]) => frases.forEach((f) => expect([f, f.length <= maximo]).toEqual([f, true]));

  it("faixas e avisos têm até 90 caracteres; espere_texto até 40; linhas de largura cheia até 44", () => {
    ate(90, [...Object.values(TEXTOS), AVISO_NOMES, RODAPE_DA_IA, FRASES.AVISO_NOMES, FRASES.SEM_EXEMPLOS, FRASES.FRASE_MAXIMA, ...FRASES.RESUMO]);
    ate(40, [FRASES.ESPERE_TEXTO_MAXIMO]);
    ate(44, [FRASES.JA_ENVIADO.enviado_texto, ...[...FRASES.SEMANAS, ...FRASES.QUINZENAS].map((p: { periodo_texto: string }) => p.periodo_texto)]);
  });

  it("a fixture usa o limite da ADR e o aviso exato", () => {
    expect(FRASES.AVISO_NOMES).toBe(AVISO_NOMES);
    for (const escopo of ["treino", "semana", "quinzena"] as const) expect(falsa.dadosDaTela(1, 101, "Ana Modelo", escopo, 21, null).limite_caracteres).toBe(LIMITE_ADR[escopo]);
    expect(FRASES.ESPERE_TEXTO_MAXIMO).toHaveLength(40);
    expect(FRASES.FRASE_MAXIMA).toHaveLength(90);
  });
});
