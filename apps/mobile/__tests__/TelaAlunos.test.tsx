import { StyleSheet } from "react-native";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";

import { TelaAlunos } from "../src/componentes/TelaAlunos";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const aluno = (id: number, nome: string, texto: string | null = "Último treino: ter, 25/11") => ({ atleta_id: id, nome, conectado_desde: "2099-11-05T12:00:00Z", conectado_texto: "Conectado desde 05/11/26", ultimo_treino_texto: texto });
const convite = (id: number, etiqueta: string | null) => ({ convite_id: id, estado: "aberto", criado_em: "2099-11-29T14:20:00", expira_em: "2099-12-01T14:20:00", expira_texto: "Vale até 01/12, 14:20", etiqueta });
const ALUNOS = [aluno(102, "Bruno Exemplo", "Sem treino nos últimos 14 dias"), aluno(101, "Ana Modelo")];
const CONVITES = [convite(901, "Ana"), convite(902, null)];

type Rota = (init?: RequestInit) => Response | Promise<Response>;
const servidor = (rotas: Record<string, Rota>) =>
  jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const chave = `${init?.method ?? "GET"} ${String(input).replace("http://api.teste", "")}`;
    const r = rotas[chave];
    if (!r) throw new Error(`sem rota ${chave}`);
    return r(init);
  }) as unknown as jest.Mock & typeof fetch;
const GET_ALUNOS = "GET /professores/1/alunos";
const GET_CONVITES = "GET /professores/1/convites?estado=aberto";
const cheio = (extra: Record<string, Rota> = {}) => servidor({ [GET_ALUNOS]: () => resposta(200, ALUNOS), [GET_CONVITES]: () => resposta(200, CONVITES), ...extra });

const tela = (f: typeof fetch, extra = {}) => <TelaAlunos apiUrl="http://api.teste" professorId={1} fetchFn={f} {...extra} />;

describe("Alunos: lista", () => {
  it("convites abertos (etiqueta ou 'Sem nome', validade, Cancelar) e alunos em ordem alfabética, sem 'Copiar' e sem ficha", async () => {
    await render(tela(cheio()));
    await screen.findByTestId("aluno-101");
    expect(screen.getByText("Alunos")).toBeTruthy();
    expect(screen.getByText("Ana")).toBeTruthy();
    expect(screen.getByText("Sem nome")).toBeTruthy();
    expect(screen.getAllByText("Vale até 01/12, 14:20")).toHaveLength(2);
    expect(screen.getByTestId("cancelar-convite-901")).toBeTruthy();
    expect(screen.queryByText(/Copiar/)).toBeNull();
    expect(screen.getByText("Alunos · 2")).toBeTruthy();
    expect(screen.getAllByText(/Exemplo|Modelo/).map((n) => n.props.children)).toEqual(["Ana Modelo", "Bruno Exemplo"]);
    expect(screen.getByText("AM")).toBeTruthy();
    expect(screen.getByText("Último treino: ter, 25/11")).toBeTruthy();
    expect(screen.getAllByText("Conectado desde 05/11/26")).toHaveLength(2); // texto pronto da API, sem o app formatar a data
    expect(screen.getByText("Sem treino nos últimos 14 dias")).toBeTruthy();
    // a linha do aluno não é um link para a ficha (Meta 16): o único botão dela é "Desfazer"
    expect(within(screen.getByTestId("aluno-101")).getAllByRole("button")).toHaveLength(1);
  });

  it("carregando mostra a frase da spec", async () => {
    const f = jest.fn(() => new Promise<Response>(() => {})) as unknown as typeof fetch;
    await render(tela(f));
    expect(screen.getByText("Carregando seus alunos...")).toBeTruthy();
  });

  it("sem alunos nem convites: o vazio da spec", async () => {
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(200, []), [GET_CONVITES]: () => resposta(200, []) })));
    expect(await screen.findByText("Você ainda não tem alunos conectados.")).toBeTruthy();
    expect(screen.queryByTestId("convites-abertos")).toBeNull();
  });

  it("só convites abertos: seção de convites e, abaixo, o vazio", async () => {
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(200, []), [GET_CONVITES]: () => resposta(200, CONVITES) })));
    expect(await screen.findByTestId("convites-abertos")).toBeTruthy();
    expect(screen.getByTestId("estado-vazio")).toBeTruthy();
  });

  it("só alunos: sem a seção de convites", async () => {
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(200, ALUNOS), [GET_CONVITES]: () => resposta(200, []) })));
    await screen.findByTestId("aluno-101");
    expect(screen.queryByTestId("convites-abertos")).toBeNull();
  });

  it("'Convidar' só aparece quando a rota liga a tela de convidar (#667), e o vazio só chama a gerar com ele", async () => {
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(200, []), [GET_CONVITES]: () => resposta(200, []) })));
    await screen.findByTestId("estado-vazio");
    expect(screen.queryByTestId("convidar")).toBeNull();
    expect(screen.queryByText("Gere um código e mande para o primeiro aluno.")).toBeNull();
    const aoConvidar = jest.fn();
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(200, []), [GET_CONVITES]: () => resposta(200, []) }), { aoConvidar }));
    await screen.findByText("Gere um código e mande para o primeiro aluno.");
    expect(screen.getByText("+ Convidar")).toBeTruthy();
    expect(screen.getByTestId("convidar").props.accessibilityLabel).toBe("Convidar aluno");
    await fireEvent.press(screen.getByTestId("convidar"));
    expect(aoConvidar).toHaveBeenCalled();
  });

  it("erro de rede e outro erro têm as frases da spec e 'Tentar de novo' busca de novo", async () => {
    let cai = true;
    const f = servidor({
      [GET_ALUNOS]: () => {
        if (cai) throw new Error("x");
        return resposta(200, ALUNOS);
      },
      [GET_CONVITES]: () => resposta(200, []),
    });
    await render(tela(f));
    expect(await screen.findByText("Não foi possível falar com o servidor")).toBeTruthy();
    cai = false;
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    expect(await screen.findByTestId("aluno-101")).toBeTruthy();
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(500, {}), [GET_CONVITES]: () => resposta(200, []) })));
    expect(await screen.findByText("Não foi possível carregar. Tente de novo mais tarde.")).toBeTruthy();
  });

  it("usa só o que a API manda: convite que não está aberto não aparece", async () => {
    await render(tela(servidor({ [GET_ALUNOS]: () => resposta(200, []), [GET_CONVITES]: () => resposta(200, [{ ...convite(5, "Velho"), estado: "vencido" }]) })));
    await screen.findByTestId("estado-vazio");
    expect(screen.queryByTestId("convites-abertos")).toBeNull();
  });
});

describe("Alunos: cancelar convite", () => {
  it("o diálogo pergunta; 'Manter convite' não chama a API; 'Cancelar convite' chama, tira da lista e avisa", async () => {
    const f = cheio({ "DELETE /professores/1/convites/901": () => resposta(204) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("cancelar-convite-901"));
    expect(screen.getByText("Cancelar este convite? O código deixa de valer.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(f.mock.calls.some((c) => c[1]?.method === "DELETE")).toBe(false);
    await fireEvent.press(screen.getByTestId("cancelar-convite-901"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(screen.queryByTestId("convite-901")).toBeNull());
    expect(screen.getByText("Convite cancelado.")).toBeTruthy();
    expect(screen.getByTestId("convite-902")).toBeTruthy();
  });

  it("409 (já não estava aberto) e 404: avisa e busca a lista de novo", async () => {
    for (const [status, corpo] of [[409, { detail: [{ type: "convite_nao_aberto" }] }], [404, { detail: [{ type: "convite_inexistente" }] }]] as const) {
      let n = 0;
      const f = servidor({
        [GET_ALUNOS]: () => resposta(200, ALUNOS),
        [GET_CONVITES]: () => resposta(200, ++n === 1 ? CONVITES : [CONVITES[1]]),
        "DELETE /professores/1/convites/901": () => resposta(status, corpo),
      });
      await render(tela(f));
      await fireEvent.press(await screen.findByTestId("cancelar-convite-901"));
      await fireEvent.press(screen.getByTestId("confirmar"));
      expect(await screen.findByText("Este convite já não estava aberto. A lista foi atualizada.")).toBeTruthy();
      await waitFor(() => expect(screen.queryByTestId("convite-901")).toBeNull());
    }
  });

  it("erro de rede e 500: faixa de erro e o convite continua na lista", async () => {
    const f = cheio({
      "DELETE /professores/1/convites/901": () => {
        throw new Error("x");
      },
      "DELETE /professores/1/convites/902": () => resposta(500, {}),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("cancelar-convite-901"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    const faixa = await screen.findByTestId("faixa-aviso");
    expect(faixa.props.accessibilityRole).toBe("alert");
    expect(screen.getByText("Não foi possível cancelar o convite. Tente de novo.")).toBeTruthy();
    expect(screen.getByTestId("convite-901")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("cancelar-convite-902"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText("Algo deu errado do nosso lado. Tente de novo mais tarde.")).toBeTruthy();
    expect(screen.getByTestId("convite-902")).toBeTruthy();
  });
});

describe("Alunos: desfazer conexão", () => {
  it("o diálogo diz o que muda, com o nome; 'Desfazer conexão' apaga e o aluno some da lista", async () => {
    const f = cheio({ "DELETE /professores/1/alunos/101": () => resposta(204) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-101"));
    expect(screen.getByText("Você deixa de ver os treinos de Ana Modelo. Para voltar a ver, a pessoa precisa aceitar um código novo.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(f.mock.calls.some((c) => c[1]?.method === "DELETE")).toBe(false);
    await fireEvent.press(screen.getByTestId("desfazer-101"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(screen.queryByTestId("aluno-101")).toBeNull());
    expect(screen.getByText("Conexão com Ana Modelo desfeita.")).toBeTruthy();
    expect(screen.getByText("Alunos · 1")).toBeTruthy();
  });

  it("o botão tem rótulo com o nome para o leitor de tela", async () => {
    await render(tela(cheio()));
    const botao = await screen.findByTestId("desfazer-101");
    expect(botao.props.accessibilityLabel).toBe("Desfazer conexão com Ana Modelo");
    const estilo = StyleSheet.flatten(typeof botao.props.style === "function" ? botao.props.style({}) : botao.props.style);
    expect(estilo.minHeight).toBeGreaterThanOrEqual(44); // alvo de toque mínimo
    expect(estilo.borderWidth).toBeGreaterThan(0); // botão visível, não link solto
  });

  it("404 (já não existia): avisa e busca de novo; sem alunos, cai no vazio", async () => {
    let n = 0;
    const f = servidor({
      [GET_ALUNOS]: () => resposta(200, ++n === 1 ? [ALUNOS[1]] : []),
      [GET_CONVITES]: () => resposta(200, []),
      "DELETE /professores/1/alunos/101": () => resposta(404, { detail: "não encontrado" }),
    });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-101"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText("Esta conexão já não existia. A lista foi atualizada.")).toBeTruthy();
    expect(await screen.findByTestId("estado-vazio")).toBeTruthy();
  });

  it("erro ao desfazer: faixa de erro e o aluno continua", async () => {
    const f = cheio({ "DELETE /professores/1/alunos/101": () => resposta(500, {}) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("desfazer-101"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText("Algo deu errado do nosso lado. Tente de novo mais tarde.")).toBeTruthy();
    expect(screen.getByTestId("aluno-101")).toBeTruthy();
  });
});

describe("Alunos: atualização", () => {
  it("ao voltar ao foco busca de novo e, se falhar, mantém a lista de antes", async () => {
    let cai = false;
    const f = servidor({
      [GET_ALUNOS]: () => {
        if (cai) throw new Error("x");
        return resposta(200, ALUNOS);
      },
      [GET_CONVITES]: () => resposta(200, []),
    });
    const { rerender } = await render(tela(f, { atualizar: 0 }));
    await screen.findByTestId("aluno-101");
    cai = true;
    await rerender(tela(f, { atualizar: 1 }));
    await waitFor(() => expect(f.mock.calls.filter((c) => String(c[0]).endsWith("/alunos")).length).toBe(2));
    expect(screen.getByTestId("aluno-101")).toBeTruthy();
    expect(screen.queryByTestId("estado-erro")).toBeNull();
  });
});
