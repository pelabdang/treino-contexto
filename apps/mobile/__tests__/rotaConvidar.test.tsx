import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.mock("expo-clipboard", () => ({ setStringAsync: jest.fn(async () => true) }));
jest.setTimeout(20000);
jest.mock("expo-router", () => ({
  router: { canGoBack: jest.fn(() => false), back: jest.fn(), replace: jest.fn(), push: jest.fn() },
}));
import { router as mockRouter } from "expo-router";

import Convidar from "../src/app/(app)/alunos/convidar";

describe("rota /alunos/convidar", () => {
  const original = globalThis.fetch;
  afterEach(() => {
    globalThis.fetch = original;
    jest.clearAllMocks();
  });
  it("gera o convite do professor da sessão e o código não vai ao endereço", async () => {
    const f = jest.fn(async (..._a: unknown[]) => ({ ok: true, status: 201, json: async () => ({ convite_id: 1, codigo: "K7M2-9QXD", expira_em: "2099-12-01T14:20:00", expira_texto: "Vale até 01/12, 11:20" }) }) as Response);
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={criarSessaoFalsa(dentroProfessor(3))}><Convidar /></ComSessao>);
    await fireEvent.press(screen.getByTestId("gerar"));
    await screen.findByTestId("cartao-codigo");
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/3/convites");
    for (const m of [mockRouter.push, mockRouter.replace] as jest.Mock[]) for (const c of m.mock.calls) expect(String(c[0])).not.toMatch(/K7M2/);
  });
  it("'Alunos' sem histórico leva à lista, e 'Ver convites abertos' também", async () => {
    globalThis.fetch = jest.fn(async () => ({ ok: false, status: 409, json: async () => ({ detail: [{ type: "limite_de_convites_abertos" }] }) }) as Response) as unknown as typeof fetch;
    await render(<ComSessao sessao={criarSessaoFalsa(dentroProfessor(3))}><Convidar /></ComSessao>);
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(mockRouter.replace).toHaveBeenCalledWith("/alunos");
    await fireEvent.press(screen.getByTestId("gerar"));
    await fireEvent.press(await screen.findByTestId("ver-convites"));
    await waitFor(() => expect(mockRouter.replace).toHaveBeenCalledTimes(2));
  });
});
