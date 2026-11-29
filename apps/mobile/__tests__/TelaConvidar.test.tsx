import { act, fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { TEXTO_PERDIDA, TelaConvidar } from "../src/componentes/TelaConvidar";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.mock("expo-clipboard", () => ({ setStringAsync: jest.fn(async () => true) }));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const CRIADO = { convite_id: 5, codigo: "K7M2-9QXD", expira_em: "2099-11-30T14:20:00", expira_texto: "Vale até 30/11, 14:20" };
const servidor = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;

const tela = (f: typeof fetch, extra = {}) => (
  <TelaConvidar
    apiUrl="http://api.teste"
    professorId={1}
    fetchFn={f}
    aoVoltar={jest.fn()}
    aoVerConvites={jest.fn()}
    aoSemAcesso={jest.fn()}
    copiar={jest.fn(async () => true)}
    compartilhar={jest.fn(async () => {})}
    {...extra}
  />
);
const gerar = () => fireEvent.press(screen.getByTestId("gerar"));
const gerado = async (extra = {}) => {
  await render(tela(servidor(201, CRIADO), extra));
  await gerar();
  await screen.findByTestId("cartao-codigo");
};

describe("Convidar: formulário", () => {
  it("inicial: título, instrução, nome opcional com dica, 'Só você vê este nome.' e Gerar código ligado", async () => {
    await render(tela(servidor(201, CRIADO)));
    expect(screen.getByText("Convidar aluno")).toBeTruthy();
    expect(screen.getByText("Gere um código e mande para o aluno. Quando ele digitar e aceitar, vocês ficam conectados.")).toBeTruthy();
    expect(screen.getByText("Nome do aluno (opcional)")).toBeTruthy();
    expect(screen.getByTestId("campo-nome").props.placeholder).toBe("Ex.: Ana");
    expect(screen.getByText("Só você vê este nome.")).toBeTruthy();
    expect(screen.getByTestId("gerar").props.accessibilityState.disabled).toBe(false);
  });

  it("nome com mais de 40 caracteres é cortado e mostra o contador 40/40", async () => {
    await render(tela(servidor(201, CRIADO)));
    expect(screen.queryByTestId("contador-nome")).toBeNull();
    await fireEvent.changeText(screen.getByTestId("campo-nome"), "a".repeat(55));
    expect(screen.getByTestId("campo-nome").props.value).toHaveLength(40);
    expect(screen.getByTestId("contador-nome").props.children).toBe("40/40");
  });

  it("gerando: o botão diz 'Gerando...' e fica desligado", async () => {
    let solta: (r: Response) => void = () => {};
    const f = jest.fn(() => new Promise<Response>((res) => (solta = res))) as unknown as typeof fetch;
    await render(tela(f));
    gerar();
    expect(await screen.findByText("Gerando...")).toBeTruthy();
    expect(screen.getByTestId("gerar").props.accessibilityState.disabled).toBe(true);
    solta(resposta(201, CRIADO));
    await screen.findByTestId("cartao-codigo");
  });
});

describe("Convidar: código gerado", () => {
  it("manda a etiqueta, mostra o cartão com código, validade, uso único e o aviso de que não volta; o formulário some", async () => {
    const f = servidor(201, CRIADO);
    await render(tela(f));
    await fireEvent.changeText(screen.getByTestId("campo-nome"), "Ana");
    await gerar();
    await screen.findByTestId("cartao-codigo");
    expect(JSON.parse(String(f.mock.calls[0][1]?.body))).toEqual({ etiqueta: "Ana" });
    expect(screen.getByTestId("codigo").props.children).toBe("K7M2-9QXD");
    expect(screen.getByText("Vale até 30/11, 14:20.")).toBeTruthy();
    expect(screen.getByText("Serve para uma pessoa só.")).toBeTruthy();
    expect(screen.getByText("Anote ou envie agora. O código não aparece de novo.")).toBeTruthy();
    expect(screen.queryByTestId("campo-nome")).toBeNull();
    expect(screen.queryByTestId("gerar")).toBeNull();
  });

  it("o leitor de tela lê o código caractere a caractere", async () => {
    await gerado();
    expect(screen.getByTestId("codigo").props.accessibilityLabel).toBe("Seu código: K, 7, M, 2, 9, Q, X, D");
  });

  it("Copiar entrega o código à área de transferência e mostra 'Código copiado.' por 3 segundos", async () => {
    jest.useFakeTimers();
    try {
      const copiar = jest.fn(async () => true);
      await gerado({ copiar });
      await fireEvent.press(screen.getByTestId("copiar"));
      expect(copiar).toHaveBeenCalledWith("K7M2-9QXD");
      expect(await screen.findByText("Código copiado.")).toBeTruthy();
      await act(async () => {
        jest.advanceTimersByTime(3100);
      });
      expect(screen.queryByText("Código copiado.")).toBeNull();
    } finally {
      jest.useRealTimers();
    }
  });

  it("copiar que falha avisa para anotar o código", async () => {
    await gerado({ copiar: jest.fn(async () => false) });
    await fireEvent.press(screen.getByTestId("copiar"));
    expect(await screen.findByText("Não foi possível copiar. Anote o código.")).toBeTruthy();
  });

  it("Compartilhar usa a frase da spec, com o nome do app, sem a etiqueta", async () => {
    const compartilhar = jest.fn(async () => {});
    await render(tela(servidor(201, CRIADO), { compartilhar }));
    await fireEvent.changeText(screen.getByTestId("campo-nome"), "Ana Silva");
    await gerar();
    await screen.findByTestId("cartao-codigo");
    await fireEvent.press(screen.getByTestId("compartilhar"));
    expect(compartilhar).toHaveBeenCalledWith("Seu código para conectar ao meu acompanhamento no Pulso: K7M2-9QXD. Vale até 30/11, 14:20.");
    expect(String(compartilhar.mock.calls[0])).not.toMatch(/Ana/);
    expect(screen.queryByTestId("faixa-falha")).toBeNull();
  });

  it("compartilhar que não abre (web sem suporte) sugere Copiar", async () => {
    await gerado({
      compartilhar: jest.fn(async () => {
        throw new Error("x");
      }),
    });
    await fireEvent.press(screen.getByTestId("compartilhar"));
    expect(await screen.findByText("Não foi possível abrir o compartilhar. Use Copiar.")).toBeTruthy();
  });

  it("'Gerar outro código' volta ao formulário vazio e o código antigo some", async () => {
    await gerado();
    await fireEvent.press(screen.getByTestId("gerar-outro"));
    expect(screen.getByTestId("campo-nome").props.value).toBe("");
    expect(screen.queryByText("K7M2-9QXD")).toBeNull();
    expect(screen.getByTestId("gerar")).toBeTruthy();
  });
});

describe("Convidar: erros", () => {
  it("sem conexão (rede): faixa da spec, o nome digitado fica e dá para tentar de novo", async () => {
    let cai = true;
    const f = jest.fn(async () => {
      if (cai) throw new Error("x");
      return resposta(201, CRIADO);
    }) as unknown as typeof fetch;
    await render(tela(f));
    await fireEvent.changeText(screen.getByTestId("campo-nome"), "Ana");
    await gerar();
    const faixa = await screen.findByTestId("faixa-erro");
    expect(faixa.props.accessibilityRole).toBe("alert");
    expect(screen.getByText("Sem conexão com a internet. Confira o sinal e tente de novo.")).toBeTruthy();
    expect(screen.getByTestId("campo-nome").props.value).toBe("Ana");
    expect(screen.getByTestId("gerar").props.accessibilityState.disabled).toBe(false);
    cai = false;
    await gerar();
    await screen.findByTestId("cartao-codigo");
  });

  it("erro do servidor: 'Não foi possível gerar o código. Tente de novo.'", async () => {
    await render(tela(servidor(500, {})));
    await gerar();
    expect(await screen.findByText("Não foi possível gerar o código. Tente de novo.")).toBeTruthy();
  });

  it("resposta sem o código: manda cancelar o convite em Alunos e gerar outro", async () => {
    await render(tela(servidor(201, {})));
    await gerar();
    expect(await screen.findByText(TEXTO_PERDIDA)).toBeTruthy();
    expect(screen.queryByTestId("cartao-codigo")).toBeNull();
  });

  it("20 convites abertos (409): faixa neutra e 'Ver convites abertos' leva à lista", async () => {
    const aoVerConvites = jest.fn();
    await render(tela(servidor(409, { detail: [{ type: "limite_de_convites_abertos" }] }), { aoVerConvites }));
    await gerar();
    expect(await screen.findByText("Você já tem 20 convites abertos. Cancele um que não vai usar e tente de novo.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("ver-convites"));
    expect(aoVerConvites).toHaveBeenCalled();
  });

  it("10 por hora (429): texto pronto da API e o botão fica desligado", async () => {
    const f = servidor(429, { detail: "x", espere_s: 720, espere_texto: "Tente de novo em 12 minutos." });
    await render(tela(f));
    await gerar();
    expect(await screen.findByText("Você criou muitos convites nesta hora. Tente de novo em 12 minutos.")).toBeTruthy();
    expect(screen.getByTestId("gerar").props.accessibilityState.disabled).toBe(true);
    expect(typeof screen.getByTestId("gerar").props.style).not.toBe("function"); // desligado: sem anel de foco
    expect(screen.getByTestId("faixa-hora").props.accessibilityRole).toBeUndefined(); // faixa neutra
    await gerar();
    expect(f).toHaveBeenCalledTimes(1);
  });

  it("conta que não é de professor (404): a rota é avisada, sem texto", async () => {
    const aoSemAcesso = jest.fn();
    await render(tela(servidor(404, { detail: "não encontrado" }), { aoSemAcesso }));
    await gerar();
    await waitFor(() => expect(aoSemAcesso).toHaveBeenCalled());
    expect(screen.queryByTestId("faixa-erro")).toBeNull();
  });

  it("'Alunos' volta", async () => {
    const aoVoltar = jest.fn();
    await render(tela(servidor(201, CRIADO), { aoVoltar }));
    await fireEvent.press(screen.getByTestId("voltar"));
    expect(aoVoltar).toHaveBeenCalled();
  });
});
