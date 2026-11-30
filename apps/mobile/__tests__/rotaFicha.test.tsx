// Rotas da ficha do aluno (#708): /alunos/<id>, /alunos/<id>/treino/<id> e as entradas pela lista de Alunos e pela caixa do dia.
import { fireEvent, render, screen } from "@testing-library/react-native";

import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";
import { limparTudo, tirarAviso } from "../src/conexoes/passagem";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

let mockParams: Record<string, string> = { atletaId: "101", id: "21" };
jest.mock("expo-router", () => ({
  useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
  useLocalSearchParams: () => mockParams,
  router: { canGoBack: jest.fn(() => false), back: jest.fn(), replace: jest.fn(), push: jest.fn() },
}));
import { router as mockRouter } from "expo-router";

import CaixaDoDia from "../src/app/(app)/(abas)/caixa-do-dia";
import Alunos from "../src/app/(app)/(abas)/alunos";
import Ficha from "../src/app/(app)/alunos/[atletaId]/index";
import TreinoDoAluno from "../src/app/(app)/alunos/[atletaId]/treino/[id]";
import { atividadesCheckin } from "../__fixtures__/checkin";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const RESUMO = {
  atleta_id: 101, nome: "Ana Modelo", conectado_texto: "Conectado desde 10/11/26", periodo_texto: "Últimos 14 dias", sem_treinos: true, sem_treinos_texto: "Ainda não há treinos.", ultimo_treino_texto: null,
  carga: { atleta_id: 101, dias: [] }, recuperacao: { estado: "sem_dados", motivo_texto: "x", noites: [] }, checkins_recentes: [],
};
const sessao = () => criarSessaoFalsa(dentroProfessor(3));

describe("rotas da ficha", () => {
  const original = globalThis.fetch;
  beforeEach(() => {
    limparTudo();
    mockParams = { atletaId: "101", id: "21" };
  });
  afterEach(() => {
    globalThis.fetch = original;
    jest.clearAllMocks();
  });

  it("/alunos/<id> busca o resumo do aluno pelo professor da sessão, e o nome nunca vai ao endereço", async () => {
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, RESUMO));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Ficha /></ComSessao>);
    await screen.findByText("Ana Modelo");
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/alunos/101/resumo");
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(mockRouter.replace).toHaveBeenCalledWith("/alunos");
  });

  it("desfazer na ficha volta à lista de Alunos com o aviso 'Conexão com ... desfeita.'", async () => {
    globalThis.fetch = jest.fn(async (_u: unknown, init?: RequestInit) => (init?.method === "DELETE" ? resposta(204) : resposta(200, RESUMO))) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Ficha /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("mais"));
    await fireEvent.press(screen.getByTestId("desfazer-conexao"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await screen.findByText("Ana Modelo").catch(() => null);
    await new Promise((r) => setTimeout(r, 0));
    expect(mockRouter.replace).toHaveBeenCalledWith("/alunos");
    expect(tirarAviso()).toEqual({ tipo: "desfeita", nome: "Ana Modelo" });
  });

  it("/alunos/<id>/treino/<id> lê o treino pela rota do professor", async () => {
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, atividadesCheckin.comCheckin));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><TreinoDoAluno /></ComSessao>);
    await screen.findByTestId("cartao-checkin-leitura");
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/alunos/101/treinos/21");
    await fireEvent.press(screen.getByLabelText("Voltar"));
    expect(mockRouter.replace).toHaveBeenCalledWith("/alunos/101");
  });

  it("tocar no aluno em Alunos abre a ficha (só o id no endereço) e 'Convidar' abre a tela de convidar", async () => {
    globalThis.fetch = jest.fn(async (url: RequestInfo | URL) =>
      resposta(200, String(url).includes("/convites") ? [] : [{ atleta_id: 101, nome: "Ana Modelo", conectado_desde: "x", conectado_texto: "Conectado desde 10/11/26", ultimo_treino_texto: "Sem treino nos últimos 14 dias" }]),
    ) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Alunos /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("aluno-101"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101");
    await fireEvent.press(screen.getByTestId("convidar"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/convidar");
  });

  it("a caixa do dia leva o nome do aluno à ficha", async () => {
    const caixa = { versao: "atencao@2", hoje: "2025-11-13", janela_atencao_dias: 7, alunos: [{ atleta_id: 101, nome: "Ana Modelo", sem_motivo: true, texto_sem_motivo: null, treinos: [] }], novos: [] };
    globalThis.fetch = jest.fn(async () => resposta(200, caixa)) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><CaixaDoDia /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("ficha-101"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101");
  });
});
