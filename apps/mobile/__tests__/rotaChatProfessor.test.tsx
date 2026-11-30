// Rotas do chat do professor (#709): /alunos/<id>/chat, /alunos/<id>/chat/<conversa> e /alunos/<id>/chat/conversas, e a entrada pelo botão da ficha.
import { fireEvent, render, screen } from "@testing-library/react-native";

import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";
import { conversa, mensagem } from "../__fixtures__/chat";
import { guardarNomeDoAluno, limparTudo, nomeDoAluno } from "../src/conexoes/passagem";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.mock("expo-clipboard", () => ({ setStringAsync: jest.fn(async () => true) }));
jest.setTimeout(20000);

let mockParams: Record<string, string> = { atletaId: "101", id: "7" };
jest.mock("expo-router", () => ({
  useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
  useLocalSearchParams: () => mockParams,
  router: { canGoBack: jest.fn(() => false), back: jest.fn(), replace: jest.fn(), push: jest.fn() },
}));
import { router as mockRouter } from "expo-router";

import Ficha from "../src/app/(app)/alunos/[atletaId]/index";
import ChatNovo from "../src/app/(app)/alunos/[atletaId]/chat/index";
import ChatConversa from "../src/app/(app)/alunos/[atletaId]/chat/[id]";
import Conversas from "../src/app/(app)/alunos/[atletaId]/chat/conversas";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const sessao = () => criarSessaoFalsa(dentroProfessor(3));
const RESUMO = {
  atleta_id: 101, nome: "Ana Modelo", conectado_texto: "Conectado desde 10/11/26", periodo_texto: "Últimos 14 dias", sem_treinos: true, sem_treinos_texto: "Ainda não há treinos.", ultimo_treino_texto: "Sem treino em 14 dias",
  carga: { atleta_id: 101, dias: [] }, recuperacao: { estado: "sem_dados", motivo_texto: "x", noites: [] }, checkins_recentes: [],
};

describe("rotas do chat do professor", () => {
  const original = globalThis.fetch;
  beforeEach(() => {
    limparTudo();
    mockParams = { atletaId: "101", id: "7" };
  });
  afterEach(() => {
    globalThis.fetch = original;
    jest.clearAllMocks();
  });

  it("a ficha guarda o nome só em memória e 'Perguntar sobre Ana' abre /alunos/<id>/chat (o nome nunca vai ao endereço)", async () => {
    globalThis.fetch = jest.fn(async () => resposta(200, RESUMO)) as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Ficha /></ComSessao>);
    await fireEvent.press(await screen.findByText("Perguntar sobre Ana"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101/chat");
    expect(nomeDoAluno(101)).toBe("Ana Modelo");
    for (const c of (mockRouter.push as jest.Mock).mock.calls) expect(String(c[0])).not.toMatch(/Ana|Modelo/);
  });

  it("/alunos/<id>/chat: título com o nome, rota do professor e '‹' volta à ficha", async () => {
    guardarNomeDoAluno(101, "Ana Modelo");
    const f = jest.fn(async (url: RequestInfo | URL, init?: RequestInit) => (String(url).includes("/treinos") ? resposta(200, { itens: [{ atividade_id: 1 }] }) : init?.method === "POST" ? resposta(201, conversa()) : resposta(200, {})));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><ChatNovo /></ComSessao>);
    expect(await screen.findByText("Sobre Ana Modelo")).toBeTruthy();
    await fireEvent.press(await screen.findByTestId("pergunta-pronta-0"));
    await screen.findByTestId("chat-resposta");
    const post = f.mock.calls.find((c) => (c[1] as RequestInit | undefined)?.method === "POST")!;
    expect(String(post[0])).toBe("http://api.teste/professores/3/alunos/101/conversas");
    await fireEvent.press(screen.getByTestId("chat-voltar"));
    expect(mockRouter.replace).toHaveBeenCalledWith("/alunos/101");
    await fireEvent.press(screen.getByTestId("chat-conversas"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101/chat/conversas");
  });

  it("/alunos/<id>/chat/<conversa>: busca pela rota do professor e o link de treino abre o treino do aluno", async () => {
    guardarNomeDoAluno(101, "Ana Modelo");
    const comTreino = conversa({ mensagens: [mensagem({ links: [{ tipo: "treino", rotulo: "Abrir treino", atividade_id: 107, data_texto: "qui 20/03" }] })] });
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, comTreino));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><ChatConversa /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("chat-link-0"));
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/alunos/101/conversas/7");
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101/treino/107");
  });

  it("/alunos/<id>/chat/conversas: lista do aluno, abre uma conversa e começa uma nova", async () => {
    guardarNomeDoAluno(101, "Ana Modelo");
    const lista = { atleta_id: 101, conversas: [{ id: 7, titulo: "Como foi a semana do aluno?", criada_em: "2025-03-20T14:32:00-03:00", atualizada_em: "2025-03-20T14:32:10-03:00" }] };
    const f = jest.fn(async (..._a: unknown[]) => resposta(200, lista));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={sessao()}><Conversas /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("conversa-7"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101/chat/7");
    await fireEvent.press(screen.getByTestId("nova-conversa"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/101/chat");
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/alunos/101/conversas");
  });
});
