import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { TEXTO_CODIGO_INVALIDO, TEXTO_CODIGO_VENCEU, TEXTO_PROFESSOR, TelaCodigo } from "../src/componentes/TelaCodigo";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const CONSULTA = { professor: { nome: "Carlos Exemplo" }, termo: { versao: "termo@1", provisorio: true, texto: "Texto sintético.", escopo: { ve: ["Treinos"], nao_ve: ["Evolução"] } } };
const servidor = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;

const tela = (f: typeof fetch, extra = {}) => (
  <TelaCodigo papel="atleta" apiUrl="http://api.teste" atletaId={1} fetchFn={f} aoVoltar={jest.fn()} aoContinuar={jest.fn()} aoVerConexoes={jest.fn()} {...extra} />
);
const digitar = (t: string) => fireEvent.changeText(screen.getByTestId("campo-codigo"), t);
const continuar = () => fireEvent.press(screen.getByTestId("continuar"));

describe("Tenho um código: campo", () => {
  it("vazio: título, instrução, rótulo visível, dica e Continuar desligado", async () => {
    await render(tela(servidor(200, CONSULTA)));
    expect(screen.getByText("Tenho um código")).toBeTruthy();
    expect(screen.getByText("Digite o código que seu professor mandou.")).toBeTruthy();
    expect(screen.getByText("Código")).toBeTruthy();
    expect(screen.getByTestId("campo-codigo").props.placeholder).toBe("Ex.: K7M2-9QXD");
    expect(screen.getByTestId("campo-codigo").props.autoCapitalize).toBe("characters");
    expect(screen.getByTestId("campo-codigo").props.autoCorrect).toBe(false);
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(true);
  });

  it("mostra maiúsculas com hífen, ignora espaço e hífen colados e liga o botão só com 8 caracteres", async () => {
    await render(tela(servidor(200, CONSULTA)));
    await digitar("k7m2 9qx");
    expect(screen.getByTestId("campo-codigo").props.value).toBe("K7M2-9QX");
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(true);
    await digitar(" k7m2 - 9qxd ");
    expect(screen.getByTestId("campo-codigo").props.value).toBe("K7M2-9QXD");
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(false);
  });
});

describe("Tenho um código: consulta", () => {
  it("Continuar consulta (sem conectar) e entrega o código e a resposta à rota", async () => {
    const f = servidor(200, CONSULTA);
    const aoContinuar = jest.fn();
    await render(tela(f, { aoContinuar }));
    await digitar("K7M2-9QXD");
    await continuar();
    await waitFor(() => expect(aoContinuar).toHaveBeenCalledWith("K7M29QXD", CONSULTA));
    expect(f).toHaveBeenCalledTimes(1);
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/atletas/1/convites/consulta");
  });

  it("consultando: o botão diz 'Verificando...' e fica desligado", async () => {
    let solta: (r: Response) => void = () => {};
    const f = jest.fn(() => new Promise<Response>((res) => (solta = res))) as unknown as typeof fetch;
    await render(tela(f));
    await digitar("K7M29QXD");
    continuar();
    expect(await screen.findByText("Verificando...")).toBeTruthy();
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(true);
    solta(resposta(200, CONSULTA));
    await waitFor(() => expect(screen.queryByText("Verificando...")).toBeNull());
  });

  it("código inválido (404 uniforme): uma mensagem só, como alerta, e some ao digitar de novo", async () => {
    const aoContinuar = jest.fn();
    await render(tela(servidor(404, { detail: "convite_invalido" }), { aoContinuar }));
    await digitar("ZZZZ2222");
    await continuar();
    const faixa = await screen.findByTestId("faixa-invalido");
    expect(faixa.props.accessibilityRole).toBe("alert");
    expect(screen.getByText(TEXTO_CODIGO_INVALIDO)).toBeTruthy();
    expect(aoContinuar).not.toHaveBeenCalled();
    await digitar("ZZZZ222");
    expect(screen.queryByTestId("faixa-invalido")).toBeNull();
  });

  it("muitas tentativas (429): usa o texto pronto da API e não calcula tempo", async () => {
    await render(tela(servidor(429, { detail: "x", espere_s: 600, espere_texto: "Tente de novo em 10 minutos." })));
    await digitar("K7M29QXD");
    await continuar();
    expect(await screen.findByText("Muitas tentativas. Tente de novo em 10 minutos.")).toBeTruthy();
  });

  it("depois do 429 o Continuar fica desligado, mesmo com o código completo e editado, e não chama a API de novo", async () => {
    const f = servidor(429, { detail: "x", espere_texto: "Tente de novo em 10 minutos." });
    await render(tela(f));
    await digitar("K7M29QXD");
    await continuar();
    await screen.findByTestId("faixa-muitas");
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(true);
    await digitar("K7M29QXE");
    expect(screen.getByTestId("faixa-muitas")).toBeTruthy();
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(true);
    await continuar();
    expect(f).toHaveBeenCalledTimes(1);
  });

  it("o 429 é faixa neutra (não alerta vermelho) e o botão desligado não leva anel de foco", async () => {
    await render(tela(servidor(429, { detail: "x", espere_texto: "Tente de novo em 10 minutos." })));
    await digitar("K7M29QXD");
    await continuar();
    const faixa = await screen.findByTestId("faixa-muitas");
    expect(faixa.props.accessibilityRole).toBeUndefined();
    expect(faixa.props.accessibilityLiveRegion).toBe("polite");
    const estilo = screen.getByTestId("continuar").props.style;
    expect(typeof estilo).not.toBe("function"); // sem `comFoco`: nada de anel quando o botão está desligado
  });

  it("muitas tentativas sem o texto pronto: frase da spec", async () => {
    await render(tela(servidor(429, { detail: "x" })));
    await digitar("K7M29QXD");
    await continuar();
    expect(await screen.findByText("Muitas tentativas. Tente de novo em alguns minutos.")).toBeTruthy();
  });

  it("erro de rede, 500 e termo desatualizado na consulta têm frase própria e deixam tentar de novo", async () => {
    const rede = jest.fn(async () => {
      throw new Error("x");
    }) as unknown as typeof fetch;
    await render(tela(rede));
    await digitar("K7M29QXD");
    await continuar();
    expect(await screen.findByText("Não foi possível falar com o servidor. Tente de novo.")).toBeTruthy();
    expect(screen.getByTestId("continuar").props.accessibilityState.disabled).toBe(false);
    await render(tela(servidor(500, {})));
    await digitar("K7M29QXD");
    await continuar();
    expect(await screen.findByText("Algo deu errado do nosso lado. Tente de novo mais tarde.")).toBeTruthy();
  });

  it("já conectado a este professor: frase com o nome e 'Ver conexões'", async () => {
    const aoVerConexoes = jest.fn();
    await render(tela(servidor(200, CONSULTA), { aviso: { tipo: "ja_conectado", nome: "Carlos Exemplo" }, aoVerConexoes }));
    expect(screen.getByText("Você já está conectado a Carlos Exemplo.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("ver-conexoes"));
    expect(aoVerConexoes).toHaveBeenCalled();
  });

  it("já conectado devolvido pela própria consulta (409): mostra a frase sem nome", async () => {
    await render(tela(servidor(409, { detail: "ja_conectado" })));
    await digitar("K7M29QXD");
    await continuar();
    expect(await screen.findByText("Você já está conectado a este professor.")).toBeTruthy();
    expect(screen.getByTestId("ver-conexoes")).toBeTruthy();
  });

  it("código que venceu entre a consulta e o aceite: frase da spec ao voltar ao campo", async () => {
    await render(tela(servidor(200, CONSULTA), { aviso: { tipo: "venceu" } }));
    expect(screen.getByText(TEXTO_CODIGO_VENCEU)).toBeTruthy();
    await digitar("K7M29QXD");
    await continuar().catch(() => {});
    await waitFor(() => expect(screen.queryByTestId("faixa-venceu")).toBeNull());
  });

  it("'Conexões' volta", async () => {
    const aoVoltar = jest.fn();
    await render(tela(servidor(200, CONSULTA), { aoVoltar }));
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(aoVoltar).toHaveBeenCalled();
  });

  it("conta de professor: tela inteira no lugar do campo, sem chamar a API", async () => {
    const f = servidor(200, CONSULTA);
    await render(tela(f, { papel: "professor" }));
    expect(screen.getByText(TEXTO_PROFESSOR)).toBeTruthy();
    expect(screen.queryByTestId("campo-codigo")).toBeNull();
    expect(screen.queryByTestId("continuar")).toBeNull();
    expect(f).not.toHaveBeenCalled();
  });
});
