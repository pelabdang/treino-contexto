import { fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";

import { TEXTO_VAZIO, TEXTO_VAZIO_DICA, TelaConexoes } from "../src/componentes/TelaConexoes";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const v = (id: number, nome: string, estado = "ativo") => ({ professor_id: id, nome, estado, termo_versao: estado === "ativo" ? "termo@1" : null, consentimento_em: null, conectado_texto: estado === "ativo" ? "Conectado desde 10/11/26" : null });
const SEU = { texto: "x", rotulo_falado: "x", quantidade: 1, acao: null };
const lista = (professores: unknown[]) => ({ atleta_id: 1, termo_vigente: "termo@1", professores, seu_professor: SEU });
const TERMO = { versao: "termo@1", provisorio: true, texto: "Primeiro parágrafo sintético.\nSegundo parágrafo sintético.", escopo: { ve: ["Treinos, check-ins e feedback"], nao_ve: ["A sua Evolução"] } };

type Rota = (init?: RequestInit) => Response | Promise<Response>;
const servidor = (rotas: Record<string, Rota>) =>
  jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const chave = `${init?.method ?? "GET"} ${String(input).replace("http://api.teste", "")}`;
    const r = rotas[chave];
    if (!r) throw new Error(`sem rota ${chave}`);
    return r(init);
  }) as unknown as jest.Mock & typeof fetch;
const GET = "GET /atletas/1/professores";
const TERMO_ROTA = "GET /termo-de-consentimento";

const tela = (f: typeof fetch, extra = {}) => <TelaConexoes apiUrl="http://api.teste" atletaId={1} fetchFn={f} aoVoltar={jest.fn()} aoTerCodigo={jest.fn()} {...extra} />;
const com = (...p: unknown[]) => servidor({ [GET]: () => resposta(200, lista(p)) });

describe("lista de conexões", () => {
  it("um cartão por professor, na ordem da API, com 'Conectado', 'O que ele vê' e 'Desfazer'", async () => {
    await render(tela(com(v(11, "Carlos Exemplo"), v(12, "Marina Exemplo"))));
    await screen.findByTestId("conexao-11");
    expect(screen.getByText("Conexões")).toBeTruthy();
    expect(screen.getByText("Quem pode ver os seus treinos.")).toBeTruthy();
    expect(screen.getAllByText(/Exemplo/).map((n) => n.props.children)).toEqual(["Carlos Exemplo", "Marina Exemplo"]);
    // "Conectado" aparece uma vez por cartão: o texto pronto da API ("Conectado desde ...") já diz tudo
    expect(screen.getAllByText("Conectado desde 10/11/26")).toHaveLength(2);
    expect(screen.queryByText("Conectado")).toBeNull();
    expect(screen.getByTestId("estado-11").props.children).toBe("Conectado desde 10/11/26");
    expect(screen.getAllByText("[check-circle-outline]", { includeHiddenElements: true })).toHaveLength(2);
    expect(screen.getByTestId("ver-11").props.accessibilityLabel).toBe("O que Carlos Exemplo vê");
    expect(screen.getByTestId("desfazer-12").props.accessibilityLabel).toBe("Desfazer conexão com Marina Exemplo");
  });

  it("'Tenho um código' continua com conexões (é como se soma o segundo professor)", async () => {
    const aoTerCodigo = jest.fn();
    await render(tela(com(v(11, "Carlos Exemplo")), { aoTerCodigo }));
    await screen.findByTestId("conexao-11");
    await fireEvent.press(screen.getByTestId("tenho-um-codigo"));
    expect(aoTerCodigo).toHaveBeenCalled();
  });

  it("aguardando (vínculo antigo do operador): palavra e ícone, dica de código novo, só 'Desfazer'", async () => {
    await render(tela(com(v(13, "Paulo Exemplo", "aguardando"))));
    await screen.findByTestId("conexao-13");
    expect(screen.getByText("Aguardando você")).toBeTruthy();
    expect(screen.getByText("Peça um código novo ao professor e toque em Tenho um código para conectar.")).toBeTruthy();
    expect(screen.queryByTestId("ver-13")).toBeNull();
    expect(screen.getByTestId("desfazer-13")).toBeTruthy();
  });

  it("termo desatualizado: 'O termo mudou' e a dica; linha legada 'revogado' não aparece", async () => {
    await render(tela(com(v(14, "Renata Modelo", "termo_desatualizado"), v(15, "Antigo Exemplo", "revogado"))));
    await screen.findByTestId("conexao-14");
    expect(screen.getByText("O termo mudou")).toBeTruthy();
    expect(screen.queryByTestId("conexao-15")).toBeNull();
  });

  it("faixa de conectado vinda do aceite", async () => {
    await render(tela(com(v(11, "Carlos Exemplo")), { aviso: { tipo: "conectado", nome: "Carlos Exemplo" } }));
    expect(await screen.findByText("Você está conectado a Carlos Exemplo.")).toBeTruthy();
  });
});

describe("estados", () => {
  it("carregando e vazio com as frases da spec", async () => {
    const f = jest.fn(() => new Promise<Response>(() => {})) as unknown as typeof fetch;
    await render(tela(f));
    expect(screen.getByText("Carregando...")).toBeTruthy();
    await render(tela(com()));
    expect(await screen.findByText(TEXTO_VAZIO)).toBeTruthy();
    expect(screen.getByText(TEXTO_VAZIO_DICA)).toBeTruthy();
    expect(screen.getByTestId("tenho-um-codigo")).toBeTruthy();
  });

  it("erro de rede e outro erro; 'Tentar de novo' busca de novo", async () => {
    let cai = true;
    const f = servidor({
      [GET]: () => {
        if (cai) throw new Error("x");
        return resposta(200, lista([v(11, "Carlos Exemplo")]));
      },
    });
    await render(tela(f));
    expect(await screen.findByText("Não foi possível falar com o servidor")).toBeTruthy();
    cai = false;
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    expect(await screen.findByTestId("conexao-11")).toBeTruthy();
    await render(tela(servidor({ [GET]: () => resposta(500, {}) })));
    expect(await screen.findByText("Não foi possível carregar. Tente de novo mais tarde.")).toBeTruthy();
  });

  it("ao voltar ao foco busca de novo e, se falhar, mantém a lista de antes", async () => {
    let cai = false;
    const f = servidor({
      [GET]: () => {
        if (cai) throw new Error("x");
        return resposta(200, lista([v(11, "Carlos Exemplo")]));
      },
    });
    const { rerender } = await render(tela(f, { atualizar: 0 }));
    await screen.findByTestId("conexao-11");
    cai = true;
    await rerender(tela(f, { atualizar: 1 }));
    await waitFor(() => expect(f).toHaveBeenCalledTimes(2));
    expect(screen.getByTestId("conexao-11")).toBeTruthy();
    expect(screen.queryByTestId("estado-erro")).toBeNull();
  });
});

describe("desfazer", () => {
  it("o diálogo diz o que muda; 'Cancelar' não chama a API; 'Desfazer' apaga, o cartão some e a faixa anuncia", async () => {
    const f = servidor({
      [GET]: () => resposta(200, lista([v(11, "Carlos Exemplo"), v(12, "Marina Exemplo")])),
      "DELETE /atletas/1/conexoes/11": () => resposta(204),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-11"));
    expect(screen.getByText("Desfazer a conexão?")).toBeTruthy();
    expect(screen.getByText("Carlos Exemplo deixa de ver os seus treinos agora. Para voltar a ver, você precisa de um código novo.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(f.mock.calls.some((c) => c[1]?.method === "DELETE")).toBe(false);
    await fireEvent.press(screen.getByTestId("desfazer-11"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(screen.queryByTestId("conexao-11")).toBeNull());
    expect(screen.getByText("Conexão desfeita.")).toBeTruthy();
    expect(screen.getByTestId("conexao-12")).toBeTruthy();
  });

  it("desfazendo: o botão diz 'Desfazendo...' e não dá para repetir", async () => {
    let solta: (r: Response) => void = () => {};
    const f = servidor({
      [GET]: () => resposta(200, lista([v(11, "Carlos Exemplo")])),
      "DELETE /atletas/1/conexoes/11": () => new Promise<Response>((res) => (solta = res)),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-11"));
    fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText("Desfazendo...")).toBeTruthy();
    solta(resposta(204));
    await waitFor(() => expect(screen.queryByTestId("conexao-11")).toBeNull());
  });

  it("erro ao desfazer (rede ou 500): a frase da spec e a conexão continua", async () => {
    const f = servidor({
      [GET]: () => resposta(200, lista([v(11, "Carlos Exemplo"), v(12, "Marina Exemplo")])),
      "DELETE /atletas/1/conexoes/11": () => {
        throw new Error("x");
      },
      "DELETE /atletas/1/conexoes/12": () => resposta(500, {}),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-11"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    const faixa = await screen.findByTestId("faixa-resultado");
    expect(faixa.props.accessibilityRole).toBe("alert");
    expect(screen.getByText("Não foi possível desfazer. Tente de novo.")).toBeTruthy();
    expect(screen.getByTestId("conexao-11")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("desfazer-12"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(screen.getByText("Não foi possível desfazer. Tente de novo.")).toBeTruthy());
    expect(screen.getByTestId("conexao-12")).toBeTruthy();
  });

  it("404 (já não existia): avisa e busca a lista de novo", async () => {
    let n = 0;
    const f = servidor({
      [GET]: () => resposta(200, lista(++n === 1 ? [v(11, "Carlos Exemplo")] : [])),
      "DELETE /atletas/1/conexoes/11": () => resposta(404, { detail: "vínculo não encontrado" }),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-11"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText("Esta conexão já não existia. A lista foi atualizada.")).toBeTruthy();
    expect(await screen.findByTestId("estado-vazio")).toBeTruthy();
  });

  it("vínculo que nunca consentiu: o diálogo não diz que ele 'deixa de ver'", async () => {
    await render(tela(com(v(13, "Paulo Exemplo", "aguardando"))));
    await fireEvent.press(await screen.findByTestId("desfazer-13"));
    expect(screen.getByText("Para conectar com Paulo Exemplo de novo, você vai precisar de um código novo.")).toBeTruthy();
  });
});

describe("O que ele vê", () => {
  it("abre o diálogo com as duas listas, a versão e o texto do termo", async () => {
    const f = servidor({ [GET]: () => resposta(200, lista([v(11, "Carlos Exemplo")])), [TERMO_ROTA]: () => resposta(200, TERMO) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("ver-11"));
    const d = await screen.findByTestId("dialogo-termo");
    expect(within(d).getByText("O que Carlos Exemplo vê")).toBeTruthy();
    expect(await within(d).findByText("Treinos, check-ins e feedback")).toBeTruthy();
    expect(within(d).getByText("A sua Evolução")).toBeTruthy();
    expect(within(d).getByText("O que ele vê")).toBeTruthy();
    expect(within(d).getByText("O que ele NÃO vê")).toBeTruthy();
    expect(within(d).getByText("Termo que você aceitou")).toBeTruthy();
    expect(within(d).getByTestId("termo-versao").props.children).toBe("Versão termo@1");
    expect(within(d).queryByTestId("termo-versao-atual")).toBeNull();
    expect(within(d).getByText("Segundo parágrafo sintético.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("fechar-termo"));
    expect(screen.queryByTestId("dialogo-termo")).toBeNull();
  });

  it("mostra a versão que o atleta aceitou e avisa quando o texto é o da versão atual", async () => {
    const aceito = { ...v(11, "Carlos Exemplo"), termo_versao: "termo@0" };
    const f = servidor({ [GET]: () => resposta(200, lista([aceito])), [TERMO_ROTA]: () => resposta(200, TERMO) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("ver-11"));
    const d = await screen.findByTestId("dialogo-termo");
    expect(await within(d).findByText("Versão termo@0")).toBeTruthy();
    expect(within(d).getByTestId("termo-versao-atual").props.children).toBe("O texto abaixo é o da versão atual, termo@1.");
    expect(within(d).getByTestId("termo-texto")).toBeTruthy();
  });

  it("termo sem as listas (versão antiga da API): mostra versão e texto", async () => {
    const f = servidor({ [GET]: () => resposta(200, lista([v(11, "Carlos Exemplo")])), [TERMO_ROTA]: () => resposta(200, { versao: "termo@1", texto: "Só o texto." }) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("ver-11"));
    expect(await screen.findByText("Só o texto.")).toBeTruthy();
    expect(screen.queryByTestId("termo-escopo")).toBeNull();
  });

  it("erro ao carregar o termo: frase e 'Tentar de novo'", async () => {
    let cai = true;
    const f = servidor({
      [GET]: () => resposta(200, lista([v(11, "Carlos Exemplo")])),
      [TERMO_ROTA]: () => (cai ? resposta(500, {}) : resposta(200, TERMO)),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("ver-11"));
    expect(await screen.findByText("Não foi possível carregar. Tente de novo.")).toBeTruthy();
    cai = false;
    await fireEvent.press(screen.getByTestId("termo-tentar"));
    expect(await screen.findByText("Primeiro parágrafo sintético.")).toBeTruthy();
  });
});
