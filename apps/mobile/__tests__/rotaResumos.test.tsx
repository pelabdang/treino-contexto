// #774: as rotas /resumos e /resumos/[escopo]/[inicio] (chave do período no endereço, nunca texto) e a abertura pelo cartão (`?gerar=1`).
import { render, screen, waitFor } from "@testing-library/react-native";

import { ComSessao } from "../__fixtures__/sessaoFalsa";
import { periodoValido, rotaDoResumo } from "../src/resumos/api";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));

// O primeiro teste leva cerca de 14 s no Docker do Windows (carga fria dos módulos); 60 s dá folga sem esconder um travamento de verdade.
jest.setTimeout(60000);

let mockParams: Record<string, string> = {};
jest.mock("expo-router", () => ({
  useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
  useLocalSearchParams: () => mockParams,
  router: { canGoBack: () => false, back: jest.fn(), replace: jest.fn(), push: jest.fn() },
  Redirect: ({ href }: { href: string }) => {
    const { Text } = require("react-native");
    return <Text testID="redireciona">{href}</Text>;
  },
}));

import Resumo from "../src/app/(app)/resumos/[escopo]/[inicio]";
import Resumos from "../src/app/(app)/resumos/index";

const resposta = (corpo: unknown, status = 200) => ({ ok: status < 300, status, json: async () => corpo }) as Response;
const original = globalThis.fetch;
afterEach(() => {
  globalThis.fetch = original;
});
const doMetodo = (f: jest.Mock, m: string) => f.mock.calls.filter((c) => (c[1] as RequestInit | undefined)?.method === m);

describe("endereços", () => {
  it("monta a rota com a chave do período e `?gerar=1` só quando pedido", () => {
    expect(rotaDoResumo("semana", "2026-12-07")).toBe("/resumos/semana/2026-12-07");
    expect(rotaDoResumo("quinzena", "2026-11-30", true)).toBe("/resumos/quinzena/2026-11-30?gerar=1");
  });
  it.each([
    ["semana", "2026-12-07", true],
    ["quinzena", "2026-11-30", true],
    ["mes", "2026-12-07", false],
    ["semana", "07/12/2026", false],
    ["semana", "2026-12-07/../x", false],
    ["semana", undefined, false],
  ])("periodoValido(%s, %s) = %s", (escopo, inicio, esperado) => {
    expect(periodoValido(escopo, inicio)).toBe(esperado);
  });
});

describe("rota /resumos", () => {
  it("busca a lista do atleta da sessão", async () => {
    const f = jest.fn(async (..._a: unknown[]) => resposta({ resumo_novo: null, itens: [] }));
    globalThis.fetch = f as unknown as typeof fetch;
    await render(
      <ComSessao>
        <Resumos />
      </ComSessao>,
    );
    await screen.findByTestId("sem-resumos");
    expect(String(f.mock.calls[0][0])).toMatch(/\/atletas\/1\/resumos$/);
  });
});

describe("rota /resumos/[escopo]/[inicio]", () => {
  const detalhe = { escopo: "semana", periodo_inicio: "2026-12-07", periodo_texto: "Semana de 07/12 a 13/12", sem_treinos_texto: null, feedback_professor: [], feedback_ia: { estado: "nao_pedido" } };
  const api = () =>
    jest.fn(async (..._a: unknown[]) => {
      const init = _a[1] as RequestInit | undefined;
      if (init?.method === "PUT") return resposta(undefined, 204);
      if (init?.method === "POST") return resposta({ estado: "pronto", texto: "Resumo da IA.", origem_texto: "ia" });
      return resposta(detalhe);
    });

  it("busca o período do endereço; sem `gerar`, não pede a IA", async () => {
    mockParams = { escopo: "semana", inicio: "2026-12-07" };
    const f = api();
    globalThis.fetch = f as unknown as typeof fetch;
    await render(
      <ComSessao>
        <Resumo />
      </ComSessao>,
    );
    await screen.findByTestId("gerar-feedback-ia");
    expect(String(f.mock.calls[0][0])).toMatch(/\/atletas\/1\/resumos\/semana\/2026-12-07$/);
    expect(doMetodo(f, "POST")).toHaveLength(0);
  });

  it("`?gerar=1`: pede a IA ao abrir", async () => {
    mockParams = { escopo: "semana", inicio: "2026-12-07", gerar: "1" };
    const f = api();
    globalThis.fetch = f as unknown as typeof fetch;
    await render(
      <ComSessao>
        <Resumo />
      </ComSessao>,
    );
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    await waitFor(() => expect(doMetodo(f, "POST")).toHaveLength(1));
  });

  it("endereço inválido volta para a lista, sem chamar a API", async () => {
    mockParams = { escopo: "ano", inicio: "2026-12-07" };
    const f = api();
    globalThis.fetch = f as unknown as typeof fetch;
    await render(
      <ComSessao>
        <Resumo />
      </ComSessao>,
    );
    expect(screen.getByTestId("redireciona")).toHaveTextContent("/resumos");
    expect(f).not.toHaveBeenCalled();
  });
});
