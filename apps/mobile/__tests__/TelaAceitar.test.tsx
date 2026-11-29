import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { TelaAceitar } from "../src/componentes/TelaAceitar";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const termo = (versao: string, extra = {}) => ({
  versao,
  provisorio: true,
  texto: "Primeiro parágrafo sintético.\nSegundo parágrafo sintético.",
  escopo: { ve: ["Treinos, check-ins e feedback", "Carga e recuperação"], nao_ve: ["A sua Evolução", "Suas conversas com o chat"] },
  ...extra,
});
const CONSULTA = { professor: { nome: "Carlos Exemplo" }, termo: termo("termo@1") };

type Rota = (init?: RequestInit) => Response | Promise<Response>;
const servidor = (rotas: Record<string, Rota>) =>
  jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const chave = `${init?.method ?? "GET"} ${String(input).replace("http://api.teste", "")}`;
    const r = rotas[chave];
    if (!r) throw new Error(`sem rota ${chave}`);
    return r(init);
  }) as unknown as jest.Mock & typeof fetch;
const ACEITE = "POST /atletas/1/conexoes";
const CONSULTAR = "POST /atletas/1/convites/consulta";

const tela = (f: typeof fetch, extra = {}) => (
  <TelaAceitar
    apiUrl="http://api.teste"
    atletaId={1}
    fetchFn={f}
    codigo="K7M29QXD"
    consulta={CONSULTA}
    aoVoltar={jest.fn()}
    aoConectar={jest.fn()}
    aoVencer={jest.fn()}
    aoJaConectado={jest.fn()}
    {...extra}
  />
);
const marcar = () => fireEvent.press(screen.getByTestId("li-e-concordo"));
const aceitar = () => fireEvent.press(screen.getByTestId("aceitar-e-conectar"));

describe("aceitar: pronto", () => {
  it("mostra quem convidou, o termo inteiro, as duas listas e o botão desligado até marcar", async () => {
    await render(tela(servidor({})));
    expect(screen.getByText("Conectar com seu professor")).toBeTruthy();
    expect(screen.getByText("Carlos Exemplo quer acompanhar seus treinos.")).toBeTruthy();
    expect(screen.getByText("O que ele vai ver")).toBeTruthy();
    expect(screen.getByText("O que ele NÃO vai ver")).toBeTruthy();
    for (const t of CONSULTA.termo.escopo.ve) expect(screen.getByText(t)).toBeTruthy();
    for (const t of CONSULTA.termo.escopo.nao_ve) expect(screen.getByText(t)).toBeTruthy();
    expect(screen.getAllByText("[check]", { includeHiddenElements: true })).toHaveLength(2);
    expect(screen.getAllByText("[close]", { includeHiddenElements: true })).toHaveLength(2);
    expect(screen.getByText("Primeiro parágrafo sintético.")).toBeTruthy();
    expect(screen.getByText("Segundo parágrafo sintético.")).toBeTruthy();
    expect(screen.getByText("Você pode desfazer a conexão quando quiser, em Conexões.")).toBeTruthy();
    expect(screen.getByTestId("li-e-concordo").props.accessibilityState.checked).toBe(false);
    expect(screen.getByTestId("aceitar-e-conectar").props.accessibilityState.disabled).toBe(true);
    await marcar();
    expect(screen.getByTestId("aceitar-e-conectar").props.accessibilityState.disabled).toBe(false);
    await marcar();
    expect(screen.getByTestId("aceitar-e-conectar").props.accessibilityState.disabled).toBe(true);
  });

  it("faixa de texto provisório só quando a API diz que é provisório", async () => {
    await render(tela(servidor({})));
    expect(screen.getByTestId("faixa-provisorio")).toBeTruthy();
    await render(tela(servidor({}), { consulta: { ...CONSULTA, termo: termo("termo@1", { provisorio: false }) } }));
    expect(screen.queryAllByTestId("faixa-provisorio")).toHaveLength(0);
  });
});

describe("aceitar: conectar", () => {
  it("envia o código e a versão do termo lida e avisa a rota com o nome", async () => {
    const f = servidor({ [ACEITE]: () => resposta(201, { professor_id: 11 }) });
    const aoConectar = jest.fn();
    await render(tela(f, { aoConectar }));
    await marcar();
    await aceitar();
    await waitFor(() => expect(aoConectar).toHaveBeenCalledWith("Carlos Exemplo"));
    expect(JSON.parse(String(f.mock.calls[0][1]?.body))).toEqual({ codigo: "K7M29QXD", termo_versao: "termo@1" });
  });

  it("conectando: o botão diz 'Conectando...' e a caixa trava", async () => {
    let solta: (r: Response) => void = () => {};
    const f = servidor({ [ACEITE]: () => new Promise<Response>((res) => (solta = res)) });
    await render(tela(f));
    await marcar();
    aceitar();
    expect(await screen.findByText("Conectando...")).toBeTruthy();
    expect(screen.getByTestId("aceitar-e-conectar").props.accessibilityState.disabled).toBe(true);
    expect(screen.getByTestId("li-e-concordo").props.accessibilityState.disabled).toBe(true);
    solta(resposta(201, {}));
  });

  it("não chama a API sem a caixa marcada", async () => {
    const f = servidor({});
    await render(tela(f));
    await aceitar();
    expect(f).not.toHaveBeenCalled();
  });

  it("código que venceu entre a consulta e o aceite (404): a rota volta ao campo", async () => {
    const aoVencer = jest.fn();
    await render(tela(servidor({ [ACEITE]: () => resposta(404, { detail: "convite_invalido" }) }), { aoVencer }));
    await marcar();
    await aceitar();
    await waitFor(() => expect(aoVencer).toHaveBeenCalled());
  });

  it("já conectado (409 ja_conectado): avisa a rota com o nome", async () => {
    const aoJaConectado = jest.fn();
    await render(tela(servidor({ [ACEITE]: () => resposta(409, { detail: "ja_conectado" }) }), { aoJaConectado }));
    await marcar();
    await aceitar();
    await waitFor(() => expect(aoJaConectado).toHaveBeenCalledWith("Carlos Exemplo"));
  });

  it("termo mudou (409 termo_desatualizado): consulta de novo, mostra o termo novo, desmarca a caixa e envia a versão nova", async () => {
    let aceites = 0;
    const f = servidor({
      [ACEITE]: () => (++aceites === 1 ? resposta(409, { detail: "termo_desatualizado" }) : resposta(201, {})),
      [CONSULTAR]: () => resposta(200, { professor: { nome: "Carlos Exemplo" }, termo: termo("termo@2", { texto: "Texto novo sintético." }) }),
    });
    const aoConectar = jest.fn();
    await render(tela(f, { aoConectar }));
    await marcar();
    await aceitar();
    expect(await screen.findByText("O texto do termo mudou. Leia de novo antes de aceitar.")).toBeTruthy();
    expect(screen.getByText("Texto novo sintético.")).toBeTruthy();
    // a faixa fica junto do botão (logo antes dele), à vista de quem acabou de tocar
    const filhos = screen.getByTestId("faixa-mudou").parent?.children ?? [];
    const idx = (id: string) => filhos.findIndex((c) => typeof c !== "string" && (c as { props?: { testID?: string } }).props?.testID === id);
    expect(idx("faixa-mudou")).toBeGreaterThan(idx("li-e-concordo"));
    expect(idx("faixa-mudou")).toBeLessThan(idx("aceitar-e-conectar"));
    expect(screen.getByTestId("li-e-concordo").props.accessibilityState.checked).toBe(false);
    expect(screen.getByTestId("aceitar-e-conectar").props.accessibilityState.disabled).toBe(true);
    expect(aoConectar).not.toHaveBeenCalled();
    await marcar();
    await aceitar();
    await waitFor(() => expect(aoConectar).toHaveBeenCalled());
    expect(JSON.parse(String(f.mock.calls[2][1]?.body)).termo_versao).toBe("termo@2");
  });

  it("termo mudou e a nova consulta dá 404: volta ao campo", async () => {
    const aoVencer = jest.fn();
    const f = servidor({
      [ACEITE]: () => resposta(409, { detail: "termo_desatualizado" }),
      [CONSULTAR]: () => resposta(404, { detail: "convite_invalido" }),
    });
    await render(tela(f, { aoVencer }));
    await marcar();
    await aceitar();
    await waitFor(() => expect(aoVencer).toHaveBeenCalled());
  });

  it("muitas tentativas (429) no aceite: texto pronto da API e a caixa continua marcada", async () => {
    await render(tela(servidor({ [ACEITE]: () => resposta(429, { detail: "x", espere_texto: "Tente de novo em 5 minutos." }) })));
    await marcar();
    await aceitar();
    expect(await screen.findByText("Muitas tentativas. Tente de novo em 5 minutos.")).toBeTruthy();
    expect(screen.getByTestId("faixa-erro").props.accessibilityRole).toBeUndefined(); // faixa neutra, não alerta vermelho
    expect(screen.getByTestId("li-e-concordo").props.accessibilityState.checked).toBe(true);
  });

  it("erro de rede: faixa da spec, caixa continua marcada, dá para tentar de novo", async () => {
    let cai = true;
    const f = servidor({
      [ACEITE]: () => {
        if (cai) throw new Error("x");
        return resposta(201, {});
      },
    });
    const aoConectar = jest.fn();
    await render(tela(f, { aoConectar }));
    await marcar();
    await aceitar();
    const faixa = await screen.findByTestId("faixa-erro");
    expect(faixa.props.accessibilityRole).toBe("alert");
    expect(screen.getByText("Não foi possível conectar. Tente de novo.")).toBeTruthy();
    expect(screen.getByTestId("li-e-concordo").props.accessibilityState.checked).toBe(true);
    cai = false;
    await aceitar();
    await waitFor(() => expect(aoConectar).toHaveBeenCalled());
  });

  it("erro do servidor (500): frase própria", async () => {
    await render(tela(servidor({ [ACEITE]: () => resposta(500, {}) })));
    await marcar();
    await aceitar();
    expect(await screen.findByText("Algo deu errado do nosso lado. Tente de novo mais tarde.")).toBeTruthy();
  });

  it("'Voltar' chama a rota", async () => {
    const aoVoltar = jest.fn();
    await render(tela(servidor({}), { aoVoltar }));
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(aoVoltar).toHaveBeenCalled();
  });
});
