// #774 (ADR 0019 item 6, adendo 25 da ADR 0004): cartão do resumo no Início, Conta → Resumos e a tela de um resumo, um teste por estado, contra respostas
// na forma do adendo (a API real ainda não existe). Só dado sintético.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";

import { CartaoResumoNovo, TEXTO_RESUMO_DO_PROFESSOR } from "../src/componentes/CartaoResumoNovo";
import { TelaConta } from "../src/componentes/TelaConta";
import { TelaInicio } from "../src/componentes/TelaInicio";
import { TelaResumo, TelaResumos, TEXTO_RESUMO_AUSENTE, TEXTO_SEM_INTERNET, TEXTO_SEM_RESUMOS } from "../src/componentes/TelasResumos";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));

jest.setTimeout(30000);

const SEMANA = { escopo: "semana" as const, periodo_inicio: "2026-12-07", periodo_texto: "Semana de 07/12 a 13/12", do_professor: true };
const QUINZENA_IA = { escopo: "quinzena" as const, periodo_inicio: "2026-11-30", periodo_texto: "Quinzena de 30/11 a 13/12", do_professor: false };
const PROF = { texto: "Resumo do professor.", origem_texto: "professor", autor_texto: "Carlos Exemplo · 14/12", editado_texto: "editado em 15/12" };
const NAO_PEDIDO = { estado: "nao_pedido", texto: null, origem_texto: null, rodape_texto: null };
const PRONTO = { estado: "pronto", texto: "Resumo da IA.", origem_texto: "ia", rodape_texto: "Gerado pela IA a partir dos seus dados. Não é uma recomendação." };
const resposta = (corpo: unknown, status = 200) => ({ ok: status < 300, status, json: async () => corpo }) as Response;
const como = (f: unknown) => f as typeof fetch;
const metodo = (f: jest.Mock, m: string) => f.mock.calls.filter((c) => c[1]?.method === m);
const ordem = (f: jest.Mock, m: string) => f.mock.calls.findIndex((c) => c[1]?.method === m);

describe("cartão do resumo (componente)", () => {
  it("do professor: título, período, a frase e 'Ler resumo'; sem botão da IA e sem 'Agora não'", async () => {
    const abrir = jest.fn();
    await render(<CartaoResumoNovo resumo={SEMANA} aoAbrir={abrir} />);
    expect(screen.getByText("RESUMO DA SEMANA")).toBeTruthy();
    expect(screen.getByText(SEMANA.periodo_texto)).toBeTruthy();
    expect(screen.getByText(TEXTO_RESUMO_DO_PROFESSOR)).toBeTruthy();
    expect(screen.queryByTestId("gerar-resumo-ia")).toBeNull();
    expect(screen.queryByText("Agora não")).toBeNull();
    await fireEvent.press(screen.getByTestId("ler-resumo"));
    expect(abrir).toHaveBeenCalledWith(false);
  });

  it("sem texto do professor: o botão 'Gerar feedback da IA', que abre pedindo (gerar = true)", async () => {
    const abrir = jest.fn();
    await render(<CartaoResumoNovo resumo={QUINZENA_IA} aoAbrir={abrir} />);
    expect(screen.getByText("RESUMO DA QUINZENA")).toBeTruthy();
    expect(screen.queryByText(TEXTO_RESUMO_DO_PROFESSOR)).toBeNull();
    expect(screen.queryByTestId("ler-resumo")).toBeNull();
    expect(screen.getByTestId("gerar-resumo-ia").props.accessibilityLabel).toBe("Gerar feedback da IA, Quinzena de 30/11 a 13/12");
    await fireEvent.press(screen.getByTestId("gerar-resumo-ia"));
    expect(abrir).toHaveBeenCalledWith(true);
  });

});

describe("cartão do resumo no Início", () => {
  const inicio = (resumos: () => Response) => jest.fn(async (url: string) => (url.endsWith("/resumos") ? resumos() : resposta({ detail: "x" }, 500)));
  const montar = (f: jest.Mock, aoAbrirResumo?: jest.Mock, atualizar = 0) => (
    <TelaInicio apiUrl="http://api" atletaId={1} fetchFn={como(f)} atualizar={atualizar} aoAbrirResumo={aoAbrirResumo} aoAbrirTreino={jest.fn()} aoResponderCheckin={jest.fn()} aoVerTodos={jest.fn()} />
  );

  it("do professor: 'Ler resumo' abre o período sem pedir a IA", async () => {
    const abrir = jest.fn();
    await render(montar(inicio(() => resposta({ resumo_novo: SEMANA, itens: [SEMANA] })), abrir));
    await screen.findByTestId("cartao-resumo-novo");
    await fireEvent.press(screen.getByTestId("ler-resumo"));
    expect(abrir).toHaveBeenCalledWith("semana", "2026-12-07", false);
  });

  it("sem professor: o botão abre o período já pedindo a IA", async () => {
    const abrir = jest.fn();
    await render(montar(inicio(() => resposta({ resumo_novo: QUINZENA_IA, itens: [QUINZENA_IA] })), abrir));
    await screen.findByTestId("cartao-resumo-novo");
    await fireEvent.press(screen.getByTestId("gerar-resumo-ia"));
    expect(abrir).toHaveBeenCalledWith("quinzena", "2026-11-30", true);
  });

  it("sem `resumo_novo` (itens só na lista): sem cartão", async () => {
    const f = inicio(() => resposta({ resumo_novo: null, itens: [SEMANA] }));
    await render(montar(f, jest.fn()));
    await waitFor(() => expect(f.mock.calls.some((c) => c[0].endsWith("/resumos"))).toBe(true));
    expect(screen.queryByTestId("cartao-resumo-novo")).toBeNull();
  });

  it("some quando a API deixa de mandar `resumo_novo` e volta quando ela manda de novo (professor editou)", async () => {
    let novo: typeof SEMANA | null = SEMANA;
    const f = inicio(() => resposta({ resumo_novo: novo, itens: [SEMANA] }));
    const { rerender } = await render(montar(f, jest.fn(), 0));
    await screen.findByTestId("cartao-resumo-novo");
    novo = null;
    await rerender(montar(f, jest.fn(), 1));
    await waitFor(() => expect(screen.queryByTestId("cartao-resumo-novo")).toBeNull());
    novo = SEMANA;
    await rerender(montar(f, jest.fn(), 2));
    expect(await screen.findByTestId("cartao-resumo-novo")).toBeTruthy();
  });

  it.each([
    ["a busca falha", () => resposta({}, 500)],
    ["a rota ainda não existe", () => resposta({ detail: "Not Found" }, 404)],
    ["corpo fora do formato", () => resposta({})],
  ])("%s: sem cartão", async (_nome, r) => {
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
    expect(screen.queryByTestId("cartao-resumo-novo")).toBeNull();
  });
});

describe("Conta → Resumos", () => {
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
    expect(screen.getByTestId("estado-carregando")).toBeTruthy();
  });

  it("lista na ordem da API, marca o que é do professor e abre o período", async () => {
    const abrir = jest.fn();
    await render(lista(async () => resposta({ resumo_novo: null, itens: [SEMANA, QUINZENA_IA] }), abrir));
    const semana = within(await screen.findByTestId("resumo-semana-2026-12-07"));
    expect(semana.getByText("Do professor")).toBeTruthy();
    expect(within(screen.getByTestId("resumo-quinzena-2026-11-30")).queryByText("Do professor")).toBeNull();
    expect(screen.getByTestId("resumo-semana-2026-12-07").props.accessibilityLabel).toBe("Semana de 07/12 a 13/12, do professor");
    await fireEvent.press(screen.getByTestId("resumo-quinzena-2026-11-30"));
    expect(abrir).toHaveBeenCalledWith("quinzena", "2026-11-30");
  });

  it("vazia: a frase pronta", async () => {
    await render(lista(async () => resposta({ resumo_novo: null, itens: [] })));
    expect(await screen.findByText(TEXTO_SEM_RESUMOS)).toBeTruthy();
  });

  it("erro do servidor, com 'Tentar de novo' que busca outra vez", async () => {
    const f = jest.fn().mockResolvedValueOnce(resposta({}, 500)).mockResolvedValue(resposta({ resumo_novo: null, itens: [SEMANA] }));
    await render(lista(f));
    expect(await screen.findByText("Não foi possível carregar.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    expect(await screen.findByTestId("resumo-semana-2026-12-07")).toBeTruthy();
  });

  it("corpo sem `itens` é erro, não lista vazia", async () => {
    await render(lista(async () => resposta({})));
    expect(await screen.findByText("Não foi possível carregar.")).toBeTruthy();
    expect(screen.queryByTestId("sem-resumos")).toBeNull();
  });

  it("sem internet", async () => {
    await render(lista(async () => Promise.reject(new Error("x"))));
    expect(await screen.findByText(TEXTO_SEM_INTERNET)).toBeTruthy();
  });
});

describe("um resumo, aberto pela lista ou pelo 'Ler resumo'", () => {
  const api = (corpo: object, post: () => Response | Promise<Response> = () => resposta(PRONTO), put: () => Response = () => resposta(undefined, 204)) =>
    jest.fn(async (_url: string, init?: RequestInit) => {
      if (init?.method === "PUT") return put();
      if (init?.method === "POST") return post();
      return resposta({ ...SEMANA, sem_treinos_texto: null, ...corpo });
    });
  const montar = (f: jest.Mock, escopo: "semana" | "quinzena" = "semana") => (
    <TelaResumo apiUrl="http://api" atletaId={1} fetchFn={como(f)} escopo={escopo} periodoInicio="2026-12-07" aoVoltar={jest.fn()} />
  );

  it("professor em cima com 'editado em'; grava a abertura uma vez, ao carregar; a IA só no toque, com o corpo do período", async () => {
    const f = api({ feedback_professor: [PROF], feedback_ia: NAO_PEDIDO });
    await render(montar(f));
    expect(await screen.findByText("Resumo do professor.")).toBeTruthy();
    expect(screen.getByText("Resumo da semana")).toBeTruthy();
    expect(screen.getByText(SEMANA.periodo_texto)).toBeTruthy();
    expect(screen.getByText("editado em 15/12")).toBeTruthy();
    expect(screen.getByText("Carlos Exemplo · 14/12")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(metodo(f, "PUT")[0][0]).toBe("http://api/atletas/1/resumos/semana/2026-12-07/visto");
    // sem toque: nada de IA e nenhum POST
    expect(screen.queryByTestId("bloco-ia")).toBeNull();
    expect(metodo(f, "POST")).toHaveLength(0);
    await fireEvent.press(screen.getByTestId("gerar-feedback-ia"));
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    expect(within(screen.getByTestId("bloco-ia")).getByText("DA IA")).toBeTruthy();
    expect(JSON.parse(metodo(f, "POST")[0][1].body)).toEqual({ escopo: "semana", periodo_inicio: "2026-12-07" });
    expect(metodo(f, "PUT")).toHaveLength(1);
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
  });

  it("a quinzena tem o próprio título", async () => {
    await render(montar(api({ escopo: "quinzena", feedback_professor: [PROF], feedback_ia: NAO_PEDIDO }), "quinzena"));
    expect(await screen.findByText("Resumo da quinzena")).toBeTruthy();
  });

  it("resumo só do professor: sem botão da IA (período fora da janela), o texto como veio", async () => {
    const f = api({ feedback_professor: [PROF], feedback_ia: null });
    await render(montar(f));
    expect(await screen.findByText("Resumo do professor.")).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
    expect(screen.queryByTestId("sem-treinos")).toBeNull();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
  });

  it("o título 'Feedback' não aparece como texto visível, mas segue para o leitor de tela", async () => {
    await render(montar(api({ feedback_professor: [PROF], feedback_ia: NAO_PEDIDO })));
    const titulo = await screen.findByText("Feedback");
    expect(JSON.stringify(titulo.props.style)).toContain('"width":1');
    expect(titulo.props.accessibilityRole).toBe("header");
  });

  it("o rodapé sob o texto da IA é o `rodape_texto` da API", async () => {
    await render(montar(api({ feedback_professor: [], feedback_ia: { ...PRONTO, rodape_texto: "Rodapé escrito pela API." } })));
    expect(await screen.findByText("Rodapé escrito pela API.")).toBeTruthy();
  });

  it("sem professor, antes do toque: o convite e o botão", async () => {
    await render(montar(api({ feedback_professor: [], feedback_ia: NAO_PEDIDO })));
    expect(await screen.findByText("Peça um resumo da IA.")).toBeTruthy();
    expect(screen.getByTestId("gerar-feedback-ia")).toBeTruthy();
    expect(screen.queryByTestId("bloco-professor")).toBeNull();
  });

  it("IA já pedida e em dia: só 'Da IA', sem botão e sem pedido", async () => {
    const f = api({ feedback_professor: [], feedback_ia: PRONTO });
    await render(montar(f));
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
    expect(metodo(f, "POST")).toHaveLength(0);
  });

  it("desatualizado: sem o texto antigo e com o botão de volta", async () => {
    await render(montar(api({ feedback_professor: [PROF], feedback_ia: { ...NAO_PEDIDO, estado: "desatualizado", texto: "Texto velho." } })));
    expect(await screen.findByText("Resumo do professor.")).toBeTruthy();
    expect(screen.queryByText("Texto velho.")).toBeNull();
    expect(screen.getByTestId("gerar-feedback-ia")).toBeTruthy();
  });

  it("sem treino no período: a frase pronta da API, sem botão, mantendo o que o professor escreveu", async () => {
    await render(montar(api({ sem_treinos_texto: "Sem treinos nesta semana.", feedback_professor: [PROF], feedback_ia: null })));
    expect(await screen.findByTestId("sem-treinos")).toHaveTextContent("Sem treinos nesta semana.");
    expect(screen.getByText("Resumo do professor.")).toBeTruthy();
    expect(screen.queryByTestId("gerar-feedback-ia")).toBeNull();
  });

  it("sem treino e sem professor: só a frase, sem cartão", async () => {
    await render(montar(api({ sem_treinos_texto: "Sem treinos nesta quinzena.", feedback_professor: [], feedback_ia: null })));
    expect(await screen.findByTestId("sem-treinos")).toHaveTextContent("Sem treinos nesta quinzena.");
    expect(screen.queryByTestId("cartao-feedback-aluno")).toBeNull();
  });

  it("indisponível: a frase da API em faixa e o botão volta", async () => {
    const f = api({ feedback_professor: [], feedback_ia: NAO_PEDIDO }, () =>
      resposta({ estado: "indisponivel", mensagem: "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde.", motivo: "x" }),
    );
    await render(montar(f));
    await fireEvent.press(await screen.findByTestId("gerar-feedback-ia"));
    expect(await screen.findByTestId("faixa-ia")).toHaveTextContent(/Ainda não foi possível gerar o feedback deste período\./);
    expect(screen.getByTestId("gerar-feedback-ia").props.accessibilityState.disabled).toBe(false);
  });

  it("429: a faixa com o `espere_texto` e o botão desligado", async () => {
    const f = api({ feedback_professor: [PROF], feedback_ia: NAO_PEDIDO }, () => resposta({ detail: "x", espere_s: 720, espere_texto: "Tente de novo em 12 minutos." }, 429));
    await render(montar(f));
    await fireEvent.press(await screen.findByTestId("gerar-feedback-ia"));
    expect(await screen.findByTestId("faixa-limite")).toHaveTextContent(/Muitos pedidos agora\. Tente de novo em 12 minutos\./);
    expect(screen.getByTestId("gerar-feedback-ia").props.accessibilityState.disabled).toBe(true);
  });

  it("sem internet ao pedir: a frase de rede, e o texto do professor continua", async () => {
    const f = api({ feedback_professor: [PROF], feedback_ia: NAO_PEDIDO }, () => Promise.reject(new Error("x")) as unknown as Response);
    await render(montar(f));
    await fireEvent.press(await screen.findByTestId("gerar-feedback-ia"));
    expect(await screen.findByTestId("faixa-ia")).toHaveTextContent(/Sem conexão com a internet/);
    expect(screen.getByText("Resumo do professor.")).toBeTruthy();
  });

  it("erro ao carregar: não grava a abertura e 'Tentar de novo' busca outra vez", async () => {
    const f = jest.fn(async (_url: string, init?: RequestInit) => (init?.method ? resposta(undefined, 204) : resposta({}, 500)));
    await render(montar(f));
    expect(await screen.findByText("Não foi possível carregar.")).toBeTruthy();
    expect(metodo(f, "PUT")).toHaveLength(0);
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    await waitFor(() => expect(f.mock.calls.filter((c) => !c[1]?.method)).toHaveLength(2));
  });

  it("sem internet ao carregar", async () => {
    await render(montar(jest.fn(async () => Promise.reject(new Error("x")))));
    expect(await screen.findByText(TEXTO_SEM_INTERNET)).toBeTruthy();
  });

  it("404: 'não está mais disponível', sem gravar nada", async () => {
    const f = jest.fn(async (_url: string, init?: RequestInit) =>
      init?.method ? resposta(undefined, 204) : resposta({ detail: [{ loc: [], msg: "x", type: "resumo_nao_encontrado" }] }, 404),
    );
    await render(montar(f));
    expect(await screen.findByTestId("resumo-ausente")).toHaveTextContent(TEXTO_RESUMO_AUSENTE);
    expect(metodo(f, "PUT")).toHaveLength(0);
  });

  it("o 'visto' que falha não derruba a tela: o resumo segue legível", async () => {
    const f = api({ feedback_professor: [PROF], feedback_ia: NAO_PEDIDO }, undefined, () => resposta({}, 500));
    await render(montar(f));
    expect(await screen.findByText("Resumo do professor.")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(screen.queryByTestId("estado-erro")).toBeNull();
  });
});

describe("um resumo aberto pelo botão do cartão (exceção do 'visto', adendo 25)", () => {
  const api = (post: () => Response | Promise<Response>, corpo: object = { feedback_professor: [], feedback_ia: NAO_PEDIDO }) =>
    jest.fn(async (_url: string, init?: RequestInit) => {
      if (init?.method === "PUT") return resposta(undefined, 204);
      if (init?.method === "POST") return post();
      return resposta({ ...QUINZENA_IA, sem_treinos_texto: null, ...corpo });
    });
  const montar = (f: jest.Mock) => <TelaResumo apiUrl="http://api" atletaId={1} fetchFn={como(f)} escopo="quinzena" periodoInicio="2026-11-30" gerarAoAbrir aoVoltar={jest.fn()} />;

  it("o pedido sai ao abrir, uma vez, e o 'visto' só depois do `200`", async () => {
    const f = api(() => resposta(PRONTO));
    await render(montar(f));
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    expect(metodo(f, "POST")).toHaveLength(1);
    expect(JSON.parse(metodo(f, "POST")[0][1].body)).toEqual({ escopo: "quinzena", periodo_inicio: "2026-11-30" });
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(ordem(f, "POST")).toBeLessThan(ordem(f, "PUT"));
  });

  it("enquanto o pedido não responde, nada é gravado", async () => {
    let solta: (r: Response) => void = () => {};
    const f = api(() => new Promise<Response>((r) => (solta = r)));
    await render(montar(f));
    await waitFor(() => expect(metodo(f, "POST")).toHaveLength(1));
    expect(screen.getByText("Gerando...")).toBeTruthy();
    expect(metodo(f, "PUT")).toHaveLength(0);
    await act(async () => solta(resposta(PRONTO)));
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
  });

  it("`429`: o pedido chegou, então o 'visto' é gravado e a faixa de espera aparece", async () => {
    const f = api(() => resposta({ detail: "x", espere_s: 720, espere_texto: "Tente de novo em 12 minutos." }, 429));
    await render(montar(f));
    expect(await screen.findByTestId("faixa-limite")).toHaveTextContent(/Tente de novo em 12 minutos\./);
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
  });

  it("indisponível (`200` sem texto): o pedido chegou, 'visto' gravado, faixa e botão de volta", async () => {
    const f = api(() => resposta({ estado: "indisponivel", mensagem: "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde." }));
    await render(montar(f));
    expect(await screen.findByTestId("faixa-ia")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
  });

  it.each([
    ["erro 500", () => resposta({ detail: "x" }, 500)],
    ["`422` periodo_invalido (a API recusou o pedido)", () => resposta({ detail: [{ loc: ["body"], msg: "período inválido", type: "periodo_invalido" }] }, 422)],
    ["`422` periodo_sem_treino", () => resposta({ detail: [{ loc: ["body"], msg: "o período não tem treinos", type: "periodo_sem_treino" }] }, 422)],
    ["sem internet", () => Promise.reject(new Error("x")) as unknown as Response],
  ])("%s: o 'visto' NÃO é gravado (o cartão continua no Início); tentar de novo e dar certo grava", async (_nome, falha) => {
    let primeira = true;
    const f = api(() => {
      if (primeira) {
        primeira = false;
        return falha();
      }
      return resposta(PRONTO);
    });
    await render(montar(f));
    expect(await screen.findByTestId("faixa-ia")).toBeTruthy();
    expect(metodo(f, "PUT")).toHaveLength(0);
    expect(screen.getByTestId("gerar-feedback-ia")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("gerar-feedback-ia"));
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(metodo(f, "POST")).toHaveLength(2);
  });

  it("sem botão na tela (sem treino, `feedback_ia` nulo): nenhum pedido, e é uma abertura comum com 'visto' ao carregar", async () => {
    const f = api(() => resposta(PRONTO), { sem_treinos_texto: "Sem treinos nesta quinzena.", feedback_professor: [], feedback_ia: null });
    await render(montar(f));
    expect(await screen.findByTestId("sem-treinos")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(metodo(f, "POST")).toHaveLength(0);
  });

  it("IA já em dia: nenhum pedido, 'visto' ao carregar", async () => {
    const f = api(() => resposta(PRONTO), { feedback_professor: [], feedback_ia: PRONTO });
    await render(montar(f));
    expect(await screen.findByText("Resumo da IA.")).toBeTruthy();
    await waitFor(() => expect(metodo(f, "PUT")).toHaveLength(1));
    expect(metodo(f, "POST")).toHaveLength(0);
  });
});
