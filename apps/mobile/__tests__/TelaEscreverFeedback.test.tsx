// Escrever feedback (#758): um teste por estado, contra um servidor falso. Dado sintético.
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { AVISO_NOMES, TelaEscreverFeedback, TEXTOS } from "../src/componentes/TelaEscreverFeedback";
import type { AlvoFeedback, DadosTelaFeedback } from "../src/feedbackProfessor/api";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const DESFEITA = { detail: [{ loc: [], msg: "x", type: "atleta_nao_encontrado" }] };
const SEM_EXEMPLOS = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo.";
const TREINO: DadosTelaFeedback = { aluno_nome: "Ana Modelo", alvo_texto: "Corrida · ter, 25/11", aviso_nomes: AVISO_NOMES, limite_caracteres: 700, feedback_professor: [], feedback_ia: null };
const ENVIADO: DadosTelaFeedback = { ...TREINO, feedback_professor: [{ texto: "Texto já enviado.", origem_texto: "professor", autor_texto: "Carlos Exemplo · 25/11", enviado_texto: "Você enviou este feedback em 25/11.", editado_texto: "editado em 26/11", enviado_em: "2025-11-25T12:00:00Z" }] };
const SEMANA: DadosTelaFeedback = {
  ...TREINO,
  alvo_texto: "Semana de 17/11 a 23/11",
  limite_caracteres: 1000,
  periodo_inicio: "2025-11-17",
  periodos: [
    { periodo_inicio: "2025-11-17", periodo_texto: "Semana de 17/11 a 23/11" },
    { periodo_inicio: "2025-11-10", periodo_texto: "Semana de 10/11 a 16/11" },
  ],
  resumo_periodo: { frases: ["3 treinos de corrida."] },
};

type Rota = (init?: RequestInit) => Response | Promise<Response>;
const servidor = (rotas: Record<string, Rota>) =>
  jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const chave = `${init?.method ?? "GET"} ${String(input).replace("http://api.teste/professores/1/alunos/101/feedbacks", "")}`;
    const r = rotas[chave];
    if (!r) throw new Error(`sem rota ${chave}`);
    return r(init);
  }) as unknown as jest.Mock & typeof fetch;

const GET_TREINO = "GET ?escopo=treino&atividade_id=21";
const comTreino = (extra: Record<string, Rota> = {}, dados: DadosTelaFeedback = TREINO) => servidor({ [GET_TREINO]: () => resposta(200, dados), ...extra });
const rascunho = (texto: string | null, extra = {}) => ({ "POST /rascunho": () => resposta(200, { texto, ...extra }) });

const props = () => ({ aoVoltar: jest.fn(), aoConcluir: jest.fn(), aoIrParaAlunos: jest.fn() });
async function abrir(f: typeof fetch, alvo: AlvoFeedback = { escopo: "treino", atividadeId: 21 }, p = props()) {
  await render(<TelaEscreverFeedback apiUrl="http://api.teste" professorId={1} atletaId={101} alvo={alvo} fetchFn={f} {...p} />);
  return p;
}
const pronto = () => screen.findByTestId("campo-feedback");
const digitar = (t: string) => fireEvent.changeText(screen.getByTestId("campo-feedback"), t);
const campo = () => screen.getByTestId("campo-feedback").props.value as string;
const desligado = (id: string) => screen.getByTestId(id).props.accessibilityState.disabled === true;
const aviso = () => screen.getByText(AVISO_NOMES);
const corpoDe = (f: jest.Mock, metodo: string) => JSON.parse(String((f.mock.calls.find((c) => (c[1] as RequestInit)?.method === metodo)![1] as RequestInit).body));

describe("carregar", () => {
  it("carregando: esqueleto e o aviso de nomes já visível", async () => {
    await abrir(servidor({ [GET_TREINO]: () => new Promise<Response>(() => {}) }));
    expect(screen.getByText("Carregando...")).toBeTruthy();
    aviso();
  });

  it("inicial: título, treino, etiqueta com o primeiro nome, contador 0/700 e Enviar desligado", async () => {
    await abrir(comTreino());
    await pronto();
    for (const t of ["Feedback do treino", "Corrida · ter, 25/11", "Seu feedback para Ana", "0/700", "Enviar para Ana", "Usar rascunho da IA", "Ana lê este texto no treino.", "Treino de Ana Modelo"]) expect(screen.getByText(t)).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    expect(screen.queryByTestId("apagar-feedback")).toBeNull();
    aviso();
  });

  it("o aviso de nomes é o que a API mandar em aviso_nomes", async () => {
    await abrir(comTreino({}, { ...TREINO, aviso_nomes: "Aviso sintético da API." }));
    await pronto();
    expect(screen.getByText("Aviso sintético da API.")).toBeTruthy();
    expect(screen.queryByText(AVISO_NOMES)).toBeNull();
  });

  it("sem limite_caracteres vale o da ADR: 700 no treino", async () => {
    await abrir(comTreino({}, { ...TREINO, limite_caracteres: undefined }));
    await pronto();
    expect(screen.getByText("0/700")).toBeTruthy();
  });

  it("erro de rede: mensagem, tentar de novo e o aviso continua", async () => {
    let vezes = 0;
    await abrir(
      servidor({
        [GET_TREINO]: () => {
          if (++vezes === 1) throw new TypeError("rede");
          return resposta(200, TREINO);
        },
      }),
    );
    expect(await screen.findByText(TEXTOS.semServidor)).toBeTruthy();
    aviso();
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    await pronto();
  });

  it("404 que não é do aluno (rota que a API ainda não tem) não diz que a conexão foi desfeita", async () => {
    await abrir(comTreino({ [GET_TREINO]: () => resposta(404, { detail: "Not Found" }) }));
    expect(await screen.findByText(TEXTOS.erroCarregar)).toBeTruthy();
    expect(screen.queryByText(TEXTOS.desfeita)).toBeNull();
  });

  it("conexão desfeita: tela cheia e 'Voltar para Alunos'", async () => {
    const p = await abrir(comTreino({ [GET_TREINO]: () => resposta(404, DESFEITA) }));
    expect(await screen.findByText(TEXTOS.desfeita)).toBeTruthy();
    await fireEvent.press(screen.getByTestId("voltar-para-alunos"));
    expect(p.aoIrParaAlunos).toHaveBeenCalled();
  });
});

describe("escrever e enviar", () => {
  it("digitando: o contador atualiza e Enviar liga; só espaços não liga", async () => {
    await abrir(comTreino());
    await pronto();
    await digitar("   ");
    expect(desligado("enviar")).toBe(true);
    await digitar("Bom ritmo.");
    expect(screen.getByText("10/700")).toBeTruthy();
    expect(desligado("enviar")).toBe(false);
    aviso();
  });

  it("texto colado acima do limite não é cortado: mostra o excesso e desliga Enviar", async () => {
    const f = comTreino();
    await abrir(f);
    await pronto();
    expect(screen.getByTestId("campo-feedback").props.maxLength).toBeUndefined();
    await digitar("a".repeat(720));
    expect(campo()).toHaveLength(720);
    expect(screen.getByText("720/700")).toBeTruthy();
    expect(screen.getByText("Passou do limite em 20. Encurte o texto para enviar.")).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    await digitar("a".repeat(700));
    expect(desligado("enviar")).toBe(false);
    expect(screen.queryByTestId("excesso")).toBeNull();
  });

  it("enviar manda o texto só no corpo, trava o campo e avisa a origem", async () => {
    let soltar: (r: Response) => void = () => {};
    const f = comTreino({ "PUT ": () => new Promise<Response>((r) => (soltar = r)) });
    const p = await abrir(f);
    await pronto();
    await digitar("  Bom ritmo.  ");
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(screen.getByText("Enviando...")).toBeTruthy();
    expect(screen.getByTestId("campo-feedback").props.editable).toBe(false);
    await act(async () => soltar(resposta(200, {})));
    expect(p.aoConcluir).toHaveBeenCalledWith("Feedback enviado para Ana.");
    expect(corpoDe(f, "PUT")).toEqual({ escopo: "treino", atividade_id: 21, texto: "Bom ritmo." });
    expect(f.mock.calls.every((c) => !String(c[0]).includes("ritmo"))).toBe(true);
  });

  it.each([
    ["servidor", () => resposta(500, {}), TEXTOS.erroEnviar],
    ["422", () => resposta(422, { detail: [] }), TEXTOS.textoRecusado],
    [
      "sem internet",
      () => {
        throw new TypeError("rede");
      },
      TEXTOS.semInternet,
    ],
  ])("erro ao enviar (%s): faixa e o texto fica", async (_n, rota, frase) => {
    const p = await abrir(comTreino({ "PUT ": rota as Rota }));
    await pronto();
    await digitar("Bom ritmo.");
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(await screen.findByText(frase)).toBeTruthy();
    expect(campo()).toBe("Bom ritmo.");
    expect(p.aoConcluir).not.toHaveBeenCalled();
    aviso();
  });

  it("conexão desfeita no envio", async () => {
    await abrir(comTreino({ "PUT ": () => resposta(404, DESFEITA) }));
    await pronto();
    await digitar("Bom ritmo.");
    await fireEvent.press(screen.getByTestId("enviar"));
    expect(await screen.findByText(TEXTOS.desfeita)).toBeTruthy();
  });
});

describe("já enviado: editar e apagar", () => {
  it("mostra o texto, as frases prontas e 'Salvar alterações', desligado até mudar", async () => {
    const f = comTreino({ "PUT ": () => resposta(200, {}) }, ENVIADO);
    const p = await abrir(f);
    await pronto();
    expect(campo()).toBe("Texto já enviado.");
    expect(screen.getByText("Você enviou este feedback em 25/11.")).toBeTruthy();
    expect(screen.getByText("editado em 26/11")).toBeTruthy();
    expect(screen.getByText("Salvar alterações")).toBeTruthy();
    expect(desligado("enviar")).toBe(true);
    aviso();
    await digitar("Texto trocado.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalled());
    expect(corpoDe(f, "PUT").texto).toBe("Texto trocado.");
  });

  it("aceita o feedback_professor da API real (lista)", async () => {
    await abrir(comTreino({}, ENVIADO));
    await pronto();
    expect(campo()).toBe("Texto já enviado.");
    expect(screen.getByText("Salvar alterações")).toBeTruthy();
    expect(screen.getByText("Apagar feedback")).toBeTruthy();
  });

  it("aceita, por compatibilidade, o objeto único", async () => {
    const objeto: DadosTelaFeedback = { ...TREINO, feedback_professor: { texto: "Texto em objeto." } };
    await abrir(comTreino({}, objeto));
    await pronto();
    expect(campo()).toBe("Texto em objeto.");
  });

  it("lista vazia: campo vazio e botão 'Enviar', sem 'Apagar'", async () => {
    await abrir(comTreino({}, TREINO));
    await pronto();
    expect(campo()).toBe("");
    expect(screen.queryByText("Salvar alterações")).toBeNull();
    expect(screen.queryByText("Apagar feedback")).toBeNull();
  });

  it("apagar pede confirmação; 'Manter' não chama nada", async () => {
    const f = comTreino({ "DELETE ?escopo=treino&atividade_id=21": () => resposta(204) }, ENVIADO);
    const p = await abrir(f);
    await pronto();
    await fireEvent.press(screen.getByTestId("apagar-feedback"));
    expect(screen.getByText("Ana deixa de ver este texto.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(f).toHaveBeenCalledTimes(1);
    await fireEvent.press(screen.getByTestId("apagar-feedback"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalledWith(TEXTOS.apagado));
  });

  it("falha ao apagar: faixa e o texto fica", async () => {
    await abrir(comTreino({ "DELETE ?escopo=treino&atividade_id=21": () => resposta(500, {}) }, ENVIADO));
    await pronto();
    await fireEvent.press(screen.getByTestId("apagar-feedback"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText(TEXTOS.erroApagar)).toBeTruthy();
    expect(campo()).toBe("Texto já enviado.");
  });
});

describe("rascunho da IA", () => {
  it("nada é pedido sozinho; no toque: 'Gerando rascunho...', preenche e mostra a linha, que some ao editar; nada é enviado", async () => {
    let soltar: (r: Response) => void = () => {};
    const f = comTreino({ "POST /rascunho": () => new Promise<Response>((r) => (soltar = r)) });
    const p = await abrir(f);
    await pronto();
    expect(f).toHaveBeenCalledTimes(1);
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(screen.getByText("Gerando rascunho...")).toBeTruthy();
    expect(desligado("usar-rascunho")).toBe(true);
    await act(async () => soltar(resposta(200, { texto: "Rascunho sintético." })));
    expect(campo()).toBe("Rascunho sintético.");
    expect(screen.getByText(TEXTOS.rascunho)).toBeTruthy();
    expect(corpoDe(f, "POST")).toEqual({ escopo: "treino", atividade_id: 21 });
    expect(p.aoConcluir).not.toHaveBeenCalled();
    aviso();
    await digitar("Rascunho sintético, revisado.");
    expect(screen.queryByTestId("linha-rascunho")).toBeNull();
  });

  it("com texto no campo pergunta antes: 'Manter o meu' preserva, 'Substituir' troca", async () => {
    await abrir(comTreino(rascunho("Rascunho sintético.")));
    await pronto();
    await digitar("O que escrevi.");
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText("Substituir o que você escreveu pelo rascunho da IA?")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(campo()).toBe("O que escrevi.");
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    await fireEvent.press(await screen.findByTestId("confirmar"));
    expect(campo()).toBe("Rascunho sintético.");
  });

  it("sem exemplos: a tela diz que o rascunho vem sem o estilo", async () => {
    await abrir(comTreino(rascunho("Rascunho sintético.", { sem_exemplos_texto: SEM_EXEMPLOS })));
    await pronto();
    expect(screen.queryByTestId("sem-exemplos")).toBeNull();
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText(SEM_EXEMPLOS)).toBeTruthy();
    aviso();
  });

  it.each([
    ["checagem (texto nulo)", () => resposta(200, { texto: null }), TEXTOS.rascunhoRecusado],
    ["checagem com a frase pronta da API (mensagem)", () => resposta(200, { texto: null, mensagem: "Frase pronta da API.", motivo: "texto_reprovado", sem_exemplos_texto: null }), "Frase pronta da API."],
    ["erro do servidor", () => resposta(503, {}), TEXTOS.rascunhoRecusado],
    [
      "sem internet",
      () => {
        throw new TypeError("rede");
      },
      TEXTOS.semInternet,
    ],
  ])("rascunho que não vem (%s): campo intacto", async (_n, rota, frase) => {
    await abrir(comTreino({ "POST /rascunho": rota as Rota }));
    await pronto();
    await digitar("O que escrevi.");
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText(frase)).toBeTruthy();
    expect(campo()).toBe("O que escrevi.");
  });

  it("429: mostra o espere_texto e desliga o botão", async () => {
    await abrir(comTreino({ "POST /rascunho": () => resposta(429, { espere_texto: "Tente de novo em 12 minutos." }) }));
    await pronto();
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    expect(await screen.findByText("Muitos rascunhos agora. Tente de novo em 12 minutos.")).toBeTruthy();
    expect(desligado("usar-rascunho")).toBe(true);
  });

  it("rascunho_disponivel falso: sem o botão, e escrever continua", async () => {
    await abrir(comTreino({}, { ...TREINO, rascunho_disponivel: false }));
    await pronto();
    expect(screen.queryByTestId("usar-rascunho")).toBeNull();
  });
});

describe("sair", () => {
  it("sem texto novo sai direto", async () => {
    const p = await abrir(comTreino({}, ENVIADO));
    await pronto();
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(p.aoVoltar).toHaveBeenCalled();
  });

  it("com texto não enviado pergunta; 'Continuar escrevendo' fica e 'Sair' sai", async () => {
    const p = await abrir(comTreino());
    await pronto();
    await digitar("Meio texto.");
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(screen.getByText("Sair sem enviar?")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(campo()).toBe("Meio texto.");
    expect(p.aoVoltar).not.toHaveBeenCalled();
    await fireEvent.press(screen.getByTestId("voltar"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(p.aoVoltar).toHaveBeenCalled();
  });
});

describe("semana e quinzena", () => {
  const GET_SEMANA = "GET ?escopo=semana";
  const OUTRA = "GET ?escopo=semana&periodo_inicio=2025-11-10";

  it("título, período e resumo prontos, limite 1000; o envio leva o periodo_inicio", async () => {
    const f = servidor({ [GET_SEMANA]: () => resposta(200, SEMANA), "PUT ": () => resposta(200, {}) });
    const p = await abrir(f, { escopo: "semana" });
    await pronto();
    for (const t of ["Feedback da semana", "Resumo do período", "3 treinos de corrida.", "0/1000", "Ana lê este texto no resumo."]) expect(screen.getByText(t)).toBeTruthy();
    aviso();
    await digitar("Semana boa.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalled());
    expect(corpoDe(f, "PUT")).toEqual({ escopo: "semana", periodo_inicio: "2025-11-17", texto: "Semana boa." });
  });

  it("sem treinos no período: frase da ADR e o campo continua livre", async () => {
    await abrir(servidor({ "GET ?escopo=quinzena": () => resposta(200, { ...SEMANA, resumo_periodo: { frases: [] } }) }), { escopo: "quinzena" });
    await pronto();
    expect(screen.getByText("Sem treinos nesta quinzena.")).toBeTruthy();
    expect(screen.getByTestId("campo-feedback").props.editable).toBe(true);
  });

  it("escolher outro período busca aquele; com texto pendente pergunta antes", async () => {
    const f = servidor({
      [GET_SEMANA]: () => resposta(200, SEMANA),
      [OUTRA]: () => resposta(200, { ...SEMANA, periodo_inicio: "2025-11-10", alvo_texto: "Semana de 10/11 a 16/11", feedback_professor: [{ texto: "Da outra semana." }] }),
    });
    await abrir(f, { escopo: "semana" });
    await pronto();
    await digitar("Meio texto.");
    await fireEvent.press(screen.getByTestId("escolher-periodo"));
    await fireEvent.press(screen.getByTestId("periodo-2025-11-10"));
    expect(screen.getByText("Trocar de período sem enviar?")).toBeTruthy();
    expect(f).toHaveBeenCalledTimes(1);
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(campo()).toBe("Da outra semana."));
    expect(screen.getByTestId("alvo").props.children).toBe("Semana de 10/11 a 16/11");
  });

  it("o feedback da IA do aluno aparece marcado 'Da IA'; sem a marca da API não aparece", async () => {
    await abrir(servidor({ [GET_SEMANA]: () => resposta(200, { ...SEMANA, feedback_ia: { texto: "Texto da IA.", origem_texto: "ia" } }) }), { escopo: "semana" });
    await pronto();
    expect(screen.getByText("Da IA")).toBeTruthy();
    expect(screen.getByLabelText("Gerado pela IA")).toBeTruthy();
    expect(screen.getByText("Texto da IA.")).toBeTruthy();
    await abrir(servidor({ [GET_SEMANA]: () => resposta(200, { ...SEMANA, feedback_ia: { texto: "Texto sem marca." } }) }), { escopo: "semana" });
    await pronto();
    expect(screen.queryByText("Texto sem marca.")).toBeNull();
  });
});
