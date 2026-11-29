// Rotas /conexoes, /conexoes/codigo e /conexoes/aceitar (#664): o fluxo inteiro, com o código só em memória (nunca no endereço).
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { ComSessao, criarSessaoFalsa, dentroProfessor } from "../__fixtures__/sessaoFalsa";
import { limparTudo } from "../src/conexoes/passagem";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

jest.mock("expo-router", () => {
  const { Text } = require("react-native");
  return {
    useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
    Redirect: ({ href }: { href: string }) => <Text testID="redirecionou">{href}</Text>,
    router: { canGoBack: jest.fn(() => false), back: jest.fn(), replace: jest.fn(), push: jest.fn() },
  };
});
import { router as mockRouter } from "expo-router";

import Aceitar from "../src/app/(app)/conexoes/aceitar";
import Codigo from "../src/app/(app)/conexoes/codigo";
import Conexoes from "../src/app/(app)/conexoes/index";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const CONSULTA = { professor: { nome: "Carlos Exemplo" }, termo: { versao: "termo@1", provisorio: false, texto: "Texto sintético.", escopo: { ve: ["Treinos"], nao_ve: ["Evolução"] } } };

describe("fluxo das conexões", () => {
  const original = globalThis.fetch;
  beforeEach(limparTudo);
  afterEach(() => {
    globalThis.fetch = original;
    jest.clearAllMocks();
  });

  it("/conexoes: 'Tenho um código' abre o campo e 'Conta' volta", async () => {
    globalThis.fetch = jest.fn(async () => resposta(200, { atleta_id: 1, termo_vigente: "termo@1", professores: [], seu_professor: { texto: "x", rotulo_falado: "x", quantidade: 0 } })) as unknown as typeof fetch;
    await render(<ComSessao><Conexoes /></ComSessao>);
    await fireEvent.press(screen.getByTestId("tenho-um-codigo"));
    expect(mockRouter.push).toHaveBeenCalledWith("/conexoes/codigo");
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(mockRouter.replace).toHaveBeenCalledWith("/conta");
  });

  it("digitar, consultar, aceitar e voltar à lista com a faixa de conectado; o código nunca vai ao endereço", async () => {
    const f = jest.fn(async (url: RequestInfo | URL) => (String(url).endsWith("/convites/consulta") ? resposta(200, CONSULTA) : resposta(201, {})));
    globalThis.fetch = f as unknown as typeof fetch;

    const campo = await render(<ComSessao><Codigo /></ComSessao>);
    await fireEvent.changeText(screen.getByTestId("campo-codigo"), "K7M2-9QXD");
    await fireEvent.press(screen.getByTestId("continuar"));
    await waitFor(() => expect(mockRouter.push).toHaveBeenCalledWith("/conexoes/aceitar"));
    for (const chamada of [...(mockRouter.push as jest.Mock).mock.calls, ...(mockRouter.replace as jest.Mock).mock.calls]) expect(String(chamada[0])).not.toMatch(/K7M2/i);
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/atletas/1/convites/consulta");
    await campo.unmount();

    const aceite = await render(<ComSessao><Aceitar /></ComSessao>);
    expect(await screen.findByText("Carlos Exemplo quer acompanhar seus treinos.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("li-e-concordo"));
    await fireEvent.press(screen.getByTestId("aceitar-e-conectar"));
    await waitFor(() => expect(mockRouter.replace).toHaveBeenCalledWith("/conexoes"));
    await aceite.unmount();

    globalThis.fetch = jest.fn(async () => resposta(200, { atleta_id: 1, termo_vigente: "termo@1", professores: [{ professor_id: 11, nome: "Carlos Exemplo", estado: "ativo" }], seu_professor: { texto: "x", rotulo_falado: "x", quantidade: 1 } })) as unknown as typeof fetch;
    await render(<ComSessao><Conexoes /></ComSessao>);
    expect(await screen.findByText("Você está conectado a Carlos Exemplo.")).toBeTruthy();
    expect(await screen.findByTestId("conexao-11")).toBeTruthy(); // a lista da API aparece abaixo da faixa
  });

  it("/conexoes/aceitar sem consulta (página recarregada) volta ao campo", async () => {
    await render(<ComSessao><Aceitar /></ComSessao>);
    expect(screen.getByTestId("redirecionou").props.children).toBe("/conexoes/codigo");
  });

  it("código que venceu no aceite volta ao campo com a frase da spec", async () => {
    globalThis.fetch = jest.fn(async (url: RequestInfo | URL) => (String(url).endsWith("/convites/consulta") ? resposta(200, CONSULTA) : resposta(404, { detail: "convite_invalido" }))) as unknown as typeof fetch;
    const campo = await render(<ComSessao><Codigo /></ComSessao>);
    await fireEvent.changeText(screen.getByTestId("campo-codigo"), "K7M29QXD");
    await fireEvent.press(screen.getByTestId("continuar"));
    await waitFor(() => expect(mockRouter.push).toHaveBeenCalledWith("/conexoes/aceitar"));
    await campo.unmount();
    await render(<ComSessao><Aceitar /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("li-e-concordo"));
    await fireEvent.press(screen.getByTestId("aceitar-e-conectar"));
    await waitFor(() => expect(mockRouter.replace).toHaveBeenCalledWith("/conexoes/codigo"));
    await render(<ComSessao><Codigo /></ComSessao>);
    expect(screen.getByText("Este código não vale mais. Peça um novo ao seu professor.")).toBeTruthy();
  });

  it("conta de professor na rota do campo: tela de aviso, sem consulta", async () => {
    const f = jest.fn();
    globalThis.fetch = f as unknown as typeof fetch;
    await render(<ComSessao sessao={criarSessaoFalsa(dentroProfessor())}><Codigo /></ComSessao>);
    expect(screen.getByTestId("codigo-professor")).toBeTruthy();
    expect(f).not.toHaveBeenCalled();
  });
});
