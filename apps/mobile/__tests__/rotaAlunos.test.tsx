import { fireEvent, render, screen } from "@testing-library/react-native";

import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);
jest.mock("expo-router", () => ({
  useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
  router: { canGoBack: jest.fn(() => false), back: jest.fn(), replace: jest.fn(), push: jest.fn() },
}));

import { router as mockRouter } from "expo-router";

import Alunos from "../src/app/(app)/(abas)/alunos";

describe("rota /alunos", () => {
  const original = globalThis.fetch;
  afterEach(() => {
    globalThis.fetch = original;
  });
  it("busca os alunos e os convites abertos do professor da sessão", async () => {
    const f = jest.fn(async (url: RequestInfo | URL) => ({ ok: true, status: 200, json: async () => (String(url).includes("/convites") ? [] : [{ atleta_id: 1, nome: "Ana Modelo" }]) }) as Response);
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={criarSessaoFalsa(dentroProfessor(3))}><Alunos /></ComSessao>);
    await screen.findByTestId("aluno-1");
    const urls = f.mock.calls.map((c) => String(c[0]));
    expect(urls).toContain("http://api.teste/professores/3/alunos");
    expect(urls).toContain("http://api.teste/professores/3/convites?estado=aberto");
  });
  it("'Convidar' abre a tela de gerar o código, e o vazio chama a gerar", async () => {
    globalThis.fetch = jest.fn(async () => ({ ok: true, status: 200, json: async () => [] }) as Response) as unknown as typeof fetch;
    await render(<ComSessao sessao={criarSessaoFalsa(dentroProfessor(3))}><Alunos /></ComSessao>);
    await screen.findByText("Gere um código e mande para o primeiro aluno.");
    await fireEvent.press(screen.getByTestId("convidar"));
    expect(mockRouter.push).toHaveBeenCalledWith("/alunos/convidar");
  });
});
