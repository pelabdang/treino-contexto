// #759 (ADR 0019, item 6): cartão do resumo no Início, lista em Conta, Resumos, e a tela de um resumo. Um teste por estado, só dado sintético.
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";

import { TelaConta } from "../src/componentes/TelaConta";
import { TelaInicio } from "../src/componentes/TelaInicio";
import { TelaResumo, TelaResumos, TEXTO_SEM_RESUMOS } from "../src/componentes/TelasResumos";

jest.mock("@expo/vector-icons", () => {
  const { Text } = require("react-native");
  return { MaterialIcons: ({ name }: { name: string }) => <Text>{name}</Text> };
});

jest.setTimeout(20000);

const SEMANA = { escopo: "semana" as const, periodo_inicio: "2025-03-10", periodo_texto: "Semana de 10/03 a 16/03", do_professor: true };
const QUINZENA = { escopo: "quinzena" as const, periodo_inicio: "2025-02-24", periodo_texto: "Quinzena de 24/02 a 09/03", do_professor: false };
const resposta = (corpo: unknown, status = 200) => ({ ok: status < 300, status, json: async () => corpo }) as Response;
const como = (f: unknown) => f as typeof fetch;

describe("cartão do resumo no Início", () => {
  const inicio = (resumos: () => Response) =>
    jest.fn(async (url: string) => (url.endsWith("/resumos") ? resumos() : resposta({ detail: "x" }, 500)));
  const montar = (f: jest.Mock, aoAbrirResumo?: jest.Mock, atualizar = 0) => (
    <TelaInicio apiUrl="http://api" atletaId={1} fetchFn={como(f)} atualizar={atualizar} aoAbrirResumo={aoAbrirResumo} aoAbrirTreino={jest.fn()} aoResponderCheckin={jest.fn()} aoVerTodos={jest.fn()} />
  );

  it("do professor: título, período, a frase e 'Ler resumo', que abre o período; sem 'Agora não'", async () => {
    const abrir = jest.fn();
    await render(montar(inicio(() => resposta({ resumo_novo: SEMANA, itens: [SEMANA] })), abrir));
    const cartao = within(await screen.findByTestId("cartao-resumo-novo"));
    expect(cartao.getByText("RESUMO DA SEMANA")).toBeTruthy();
    expect(cartao.getByText(SEMANA.periodo_texto)).toBeTruthy();
    expect(cartao.getByText("Seu professor escreveu um resumo.")).toBeTruthy();
    expect(screen.queryByText("Agora não")).toBeNull();
    await fireEvent.press(screen.getByTestId("ler-resumo"));
    expect(abrir).toHaveBeenCalledWith("semana", "2025-03-10");
  });

  it("sem texto de professor: o convite da IA", async () => {
    await render(montar(inicio(() => resposta({ resumo_novo: QUINZENA, itens: [QUINZENA] })), jest.fn()));
    const cartao = within(await screen.findByTestId("cartao-resumo-novo"));
    expect(cartao.getByText("RESUMO DA QUINZENA")).toBeTruthy();
    expect(cartao.getByText("Peça um resumo da IA.")).toBeTruthy();
  });

  it("some quando a API não manda mais `resumo_novo` e volta quando o professor edita (a API manda de novo)", async () => {
    let novo: typeof SEMANA | null = SEMANA;
    const f = inicio(() => resposta({ resumo_novo: novo, itens: [SEMANA] }));
    const abrir = jest.fn();
    const { rerender } = await render(montar(f, abrir, 0));
    await screen.findByTestId("cartao-resumo-novo");
    novo = null;
    await rerender(montar(f, abrir, 1));
    await waitFor(() => expect(screen.queryByTestId("cartao-resumo-novo")).toBeNull());
    novo = SEMANA;
    await rerender(montar(f, abrir, 2));
    expect(await screen.findByTestId("cartao-resumo-novo")).toBeTruthy();
  });

  it.each([
    ["a busca falha", () => resposta({}, 500)],
    ["a rota ainda não existe", () => resposta({ detail: "Not Found" }, 404)],
    ["corpo fora do formato", () => resposta({})],
  ])("%s: sem cartão e sem erro novo", async (_nome, r) => {
    const f = inicio(r);
    await render(montar(f, jest.fn()));
    await waitFor(() => expect(f.mock.calls.some((c) => c[0].endsWith("/resumos"))).toBe(true));
    expect(screen.queryByTestId("cartao-resumo-novo")).toBeNull();
  });

  it("sem `aoAbrirResumo`, nem busca", async () => {
    const f = inicio(() => resposta({ resumo_novo: SEMANA, itens: [] }));
    await render(montar(f));
    await waitFor(() => expect(f).toHaveBeenCalled());
    expect(f.mock.calls.some((c) => c[0].endsWith("/resumos"))).toBe(false);
  });
});

describe("Conta, Resumos", () => {
  it("a linha 'Resumos' é só do atleta", async () => {
    const abrir = jest.fn();
    const { rerender } = await render(<TelaConta papel="atleta" nome="Ana Modelo" aoAbrirResumos={abrir} aoTrocarSenha={jest.fn()} aoSair={jest.fn()} />);
    await fireEvent.press(screen.getByTestId("conta-resumos"));
    expect(abrir).toHaveBeenCalled();
    await rerender(<TelaConta papel="professor" nome="Carlos Exemplo" aoAbrirResumos={abrir} aoTrocarSenha={jest.fn()} aoSair={jest.fn()} />);
    expect(screen.queryByTestId("conta-resumos")).toBeNull();
  });

  const lista = (f: unknown, aoAbrir = jest.fn()) => <TelaResumos apiUrl="http://api" atletaId={1} fetchFn={como(f)} aoVoltar={jest.fn()} aoAbrir={aoAbrir} />;

  it("carregando", async () => {
    await render(lista(() => new Promise(() => {})));
    expect(screen.getByText("Carregando...")).toBeTruthy();
  });

  it("lista na ordem da API, marca o do professor e abre o período", async () => {
    const abrir = jest.fn();
    await render(lista(async () => resposta({ resumo_novo: null, itens: [SEMANA, QUINZENA] }), abrir));
    const semana = within(await screen.findByTestId("resumo-semana-2025-03-10"));
    expect(semana.getByText("Do seu professor")).toBeTruthy();
    expect(within(screen.getByTestId("resumo-quinzena-2025-02-24")).queryByText("Do seu professor")).toBeNull();
    await fireEvent.press(screen.getByTestId("resumo-quinzena-2025-02-24"));
    expect(abrir).toHaveBeenCalledWith("quinzena", "2025-02-24");
  });

  it("vazia", async () => {
    await render(lista(async () => resposta({ resumo_novo: null, itens: [] })));
    expect(await screen.findByText(TEXTO_SEM_RESUMOS)).toBeTruthy();
  });

  it("erro do servidor, com 'Tentar de novo' que busca outra vez", async () => {
    const f = jest.fn().mockResolvedValueOnce(resposta({}, 500)).mockResolvedValue(resposta({ resumo_novo: null, itens: [SEMANA] }));
    await render(lista(f));
    expect(await screen.findByText("Não foi possível carregar.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    expect(await screen.findByTestId("resumo-semana-2025-03-10")).toBeTruthy();
  });

  it("sem internet", async () => {
    await render(lista(async () => Promise.reject(new Error("x"))));
    expect(await screen.findByText(/Sem conexão com a internet/)).toBeTruthy();
  });
});

describe("um resumo", () => {
  const PROF = { texto: "Resumo do professor.", autor_texto: "Carlos Exemplo · 18/03", editado_texto: "editado em 19/03" };
  const api = (corpo: object, status = 200) =>
    jest.fn(async (_url: string, init?: RequestInit) => {
      if (init?.method === "PUT") return resposta(undefined, 204);
      if (init?.method === "POST") return resposta({ estado: "pronto", texto: "Resumo da IA.", origem_texto: "ia" });
      return resposta({ ...SEMANA, ...corpo }, status);
    });
  const montar = (f: jest.Mock) => <TelaResumo apiUrl="http://api" atletaId={1} fetchFn={como(f)} escopo="semana" periodoInicio="2025-03-10" aoVoltar={jest.fn()} />;
  const metodo = (f: jest.Mock, m: string) => f.mock.calls.filter((c) => c[1]?.method === m);

  it("professor em cima com 'editado em', grava a abertura uma vez e gera o da IA do período no toque", async () => {
    const f = api({ feedback_professor: [PROF], feedback_ia: { estado: "nao_pedido" } });
    await render(montar(f));
    expect(await screen.findByText("Resumo do professor.")).toBeTruthy();
    expect(screen.getByText("Resumo da semana")).toBeTruthy();
    expect(screen.getByText(SEMANA.periodo_texto)).toBeTruthy();
    expect(screen.getByText("editado em 19/03")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(metodo(f, "PUT")[0][0]).toBe("http://api/atletas/1/resumos/semana/2025-03-10/visto");
    await fireEvent.press(screen.getByTestId("gerar-feedback-ia"));
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    expect(JSON.parse(metodo(f, "POST")[0][1].body)).toEqual({ escopo: "semana", periodo_inicio: "2025-03-10" });
  });

  it("sem professor: o convite do resumo da IA", async () => {
    await render(montar(api({ feedback_professor: [], feedback_ia: { estado: "nao_pedido" } })));
    expect(await screen.findByText("Peça um resumo da IA.")).toBeTruthy();
    expect(screen.queryByTestId("sem-treinos")).toBeNull();
  });

  it("sem treino no período: a frase da ADR e sem botão, mantendo o que o professor escreveu", async () => {
    await render(montar(api({ feedback_professor: [PROF], feedback_ia: null })));
    expect(await screen.findByTestId("sem-treinos")).toHaveTextContent("Sem treinos nesta semana");
    expect(screen.getByText("Resumo do professor.")).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
  });

  it("erro: não grava a abertura", async () => {
    const f = api({}, 500);
    await render(montar(f));
    expect(await screen.findByText("Não foi possível carregar.")).toBeTruthy();
    expect(metodo(f, "PUT")).toHaveLength(0);
  });
});
