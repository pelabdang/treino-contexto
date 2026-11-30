import { fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";

import { atividadesCheckin, MARCADOR } from "../__fixtures__/checkin";
import { TEXTO_DESFEITA, TelaFicha } from "../src/componentes/TelaFicha";
import { TelaTreino } from "../src/componentes/TelaTreino";
import { buscarTreinoDoAluno } from "../src/ficha/api";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const dia = (i: number, ctl: number, atl: number) => ({ data: `2025-03-${7 + i}`, ctl, atl, tsb: 0, carga: 0, atividades: 0, calculadas: 0, sem_carga: 0, aprendendo: false, ctl_texto: `${ctl}`, atl_texto: `${atl}` });
const carga = { atleta_id: 101, aviso: null, dias: [dia(0, 40, 50), dia(1, 44, 58)], frase_forma: { tipo: "acima", tendencia: "subiu", texto: "Frase da quinzena.", versao: "frase_forma@1" }, periodo: null, totais: {}, versao: "serie_carga@2", versao_carga: "carga@2" };
const RESUMO = {
  atleta_id: 101,
  nome: "Ana Modelo",
  conectado_texto: "Conectado desde 10/11/26",
  periodo_texto: "Últimos 14 dias",
  sem_treinos: false,
  sem_treinos_texto: null,
  ultimo_treino_texto: "Último treino: ter, 25/11",
  carga,
  recuperacao: {
    versao: "recuperacao_resumo@1",
    estado: "ok",
    motivo_texto: null,
    noites: [
      { data_texto: "ter, 25/11", medidas: [
        { chave: "sono", rotulo: "Sono", estado: "dentro", valor_texto: "7 h 10 min", normal_texto: "Normal: 6 h 50 min a 7 h 40 min", diferenca_texto: null, texto: "Sono 7 h 10 min" },
        { chave: "vfc", rotulo: "VFC", estado: "fora", valor_texto: "48 ms", normal_texto: "Normal: 55 a 70 ms", diferenca_texto: "7 ms abaixo do normal", texto: "VFC 48 ms" },
      ] },
    ],
  },
  checkins_recentes: [
    { atividade_id: 11, data_texto: "ter, 25/11", modalidade: "corrida", pse_texto: "PSE 6", sensacao_texto: "Bem", atalhos: [{ chave: "dor", texto: "Dor no joelho" }], observacao_texto: "OBSERVACAO-SINTETICA-LIVRE" },
    { atividade_id: 12, data_texto: "qua, 26/11", modalidade: "natacao", pse_texto: "PSE 4", sensacao_texto: "Muito bem", atalhos: [], observacao_texto: null },
  ],
};
const item = (id: number, extra = {}) => ({
  atividade_id: id, inicio: "2025-03-18T09:30:00Z", data_local: "2025-03-18", hora_local: "06:30", modalidade: "corrida", subtipo: "rua", tipo_treino: "leve", duracao_s: 3125, duracao: "0:52:05",
  distancia_m: 10000, distancia: "10,00 km", destaque: null, checkin_estado: "feito", feedback_estado: "pronto", normal_estado: "dentro", ...extra,
});
const SEMANA = { atleta_id: 101, em: "2026-03-10", vigente: { vigente_desde: "2026-03-02", definido_por: "atleta", definido_em: "2026-03-01T21:10:00-03:00", itens: [{ dia_semana: 1, dia_semana_texto: "segunda", modalidade: "natacao", tipo_treino: null }, { dia_semana: 2, dia_semana_texto: "terça", modalidade: "corrida", tipo_treino: "fartlek" }] }, vigencias: [], atualizada_texto: "Atualizada em 01/03/26" };

type Rota = (init?: RequestInit) => Response | Promise<Response>;
const servidor = (rotas: Record<string, Rota>) =>
  jest.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const chave = `${init?.method ?? "GET"} ${String(input).replace("http://api.teste", "")}`;
    const r = rotas[chave];
    if (!r) throw new Error(`sem rota ${chave}`);
    return r(init);
  }) as unknown as jest.Mock & typeof fetch;
const B = "/professores/1/alunos/101";
const completo = (extra: Record<string, Rota> = {}) =>
  servidor({
    [`GET ${B}/resumo`]: () => resposta(200, RESUMO),
    [`GET ${B}/treinos?limite=10`]: () => resposta(200, { atleta_id: 101, limite: 10, itens: [item(21), item(22, { modalidade: "natacao" })], proximo: "cursor-2" }),
    [`GET ${B}/semana-padrao`]: () => resposta(200, SEMANA),
    ...extra,
  });
const tela = (f: typeof fetch, extra = {}) => (
  <TelaFicha apiUrl="http://api.teste" professorId={1} atletaId={101} fetchFn={f} aoVoltar={jest.fn()} aoAbrirTreino={jest.fn()} aoDesfeita={jest.fn()} {...extra} />
);

describe("ficha: resumo", () => {
  it("cabeçalho com nome e 'Conectada desde' prontos, seletor com texto e Resumo aberto", async () => {
    await render(tela(completo()));
    expect(await screen.findByText("Ana Modelo")).toBeTruthy();
    expect(screen.getByTestId("conectado").props.children).toBe("Conectado desde 10/11/26");
    for (const t of ["Resumo", "Treinos", "Semana"]) expect(screen.getByText(t)).toBeTruthy();
    expect(screen.getByTestId("secao-resumo").props.accessibilityState.selected).toBe(true);
    expect(screen.getByTestId("secao-treinos").props.accessibilityState.selected).toBe(false);
  });

  it("o título do cartão e a frase de análise vêm da API; recuperação por noite, com normal e diferença prontos", async () => {
    await render(tela(completo()));
    await screen.findByText("Ana Modelo");
    expect(screen.getAllByText("Últimos 14 dias")).toHaveLength(1); // um título só, neutro, sem duplicar com rótulo de seção
    expect(screen.queryByText("Seus últimos 14 dias")).toBeNull(); // quem lê é o professor, sobre o aluno
    expect(screen.getByText("Frase da quinzena.")).toBeTruthy();
    expect(screen.getByText("ter, 25/11")).toBeTruthy();
    expect(screen.getByText("7 h 10 min")).toBeTruthy();
    expect(screen.getByText("Normal: 55 a 70 ms · 7 ms abaixo do normal")).toBeTruthy();
  });

  it("recuperação sem dados: o motivo pronto da API, nunca zero", async () => {
    const r = { ...RESUMO, recuperacao: { versao: "recuperacao_resumo@1", estado: "sem_dados", motivo_texto: "Sem sono, VFC nem FC de repouso importados nesse período.", noites: [] } };
    await render(tela(servidor({ [`GET ${B}/resumo`]: () => resposta(200, r) })));
    expect(await screen.findByText("Sem sono, VFC nem FC de repouso importados nesse período.")).toBeTruthy();
  });

  it("check-ins recentes (só os que têm check-in): PSE, sensação e atalhos em palavras; toque abre o treino; a observação livre não aparece na lista", async () => {
    const aoAbrirTreino = jest.fn();
    await render(tela(completo(), { aoAbrirTreino }));
    await screen.findByText("Ana Modelo");
    expect(screen.getByText("ter, 25/11 · Corrida · PSE 6")).toBeTruthy();
    expect(screen.getByText("Bem · Dor no joelho")).toBeTruthy();
    expect(screen.getByText("qua, 26/11 · Natação · PSE 4")).toBeTruthy();
    expect(screen.getByTestId("checkin-11").props.accessibilityLabel).toBe("ter, 25/11 · Corrida · PSE 6. Bem · Dor no joelho. Abre o treino.");
    expect(screen.queryByText(/OBSERVACAO-SINTETICA-LIVRE/)).toBeNull();
    await fireEvent.press(screen.getByTestId("checkin-11"));
    expect(aoAbrirTreino).toHaveBeenCalledWith(11);
  });

  it("aluno sem treino: só a frase pronta da API", async () => {
    const r = { ...RESUMO, sem_treinos: true, sem_treinos_texto: "Ainda não há treinos. Quando o primeiro for sincronizado, ele aparece aqui." };
    await render(tela(servidor({ [`GET ${B}/resumo`]: () => resposta(200, r) })));
    expect(await screen.findByText("Ainda não há treinos. Quando o primeiro for sincronizado, ele aparece aqui.")).toBeTruthy();
    expect(screen.queryByTestId("recuperacao")).toBeNull();
  });

  it("não há Evolução nem conversas do atleta em lugar nenhum", async () => {
    await render(tela(completo()));
    await screen.findByText("Ana Modelo");
    expect(screen.queryByText(/Evolução/)).toBeNull();
    expect(screen.queryByText(/chat/i)).toBeNull();
    expect(screen.queryByTestId("perguntar")).toBeNull(); // o chat do professor é de outra issue
  });

  it("'Perguntar sobre Ana' só aparece quando a rota liga o chat do professor", async () => {
    const aoPerguntar = jest.fn();
    await render(tela(completo(), { aoPerguntar }));
    await fireEvent.press(await screen.findByText("Perguntar sobre Ana"));
    expect(aoPerguntar).toHaveBeenCalled();
  });
});

describe("ficha: estados", () => {
  it("carregando: a frase da spec", async () => {
    const f = jest.fn(() => new Promise<Response>(() => {})) as unknown as typeof fetch;
    await render(tela(f));
    expect(screen.getByText("Carregando a ficha...")).toBeTruthy();
  });

  it("erro de rede e outro erro; 'Tentar de novo' busca de novo", async () => {
    let cai = true;
    const f = servidor({
      [`GET ${B}/resumo`]: () => {
        if (cai) throw new Error("x");
        return resposta(200, RESUMO);
      },
    });
    await render(tela(f));
    expect(await screen.findByText("Não foi possível falar com o servidor")).toBeTruthy();
    cai = false;
    await fireEvent.press(screen.getByTestId("tentar-de-novo"));
    expect(await screen.findByText("Ana Modelo")).toBeTruthy();
    await render(tela(servidor({ [`GET ${B}/resumo`]: () => resposta(500, {}) })));
    expect(await screen.findByText("Não foi possível carregar. Tente de novo mais tarde.")).toBeTruthy();
  });

  it("404: tela cheia 'Esta conexão foi desfeita.' e 'Voltar para Alunos'", async () => {
    const aoVoltar = jest.fn();
    await render(tela(servidor({ [`GET ${B}/resumo`]: () => resposta(404, { detail: [{ type: "atleta_nao_encontrado" }] }) }), { aoVoltar }));
    expect(await screen.findByText(TEXTO_DESFEITA)).toBeTruthy();
    expect(TEXTO_DESFEITA).toBe("Esta conexão foi desfeita.");
    await fireEvent.press(screen.getByTestId("voltar-para-alunos"));
    expect(aoVoltar).toHaveBeenCalled();
  });

  it("ao voltar ao foco busca de novo; se falhar, a ficha de antes fica", async () => {
    let cai = false;
    const f = servidor({
      [`GET ${B}/resumo`]: () => {
        if (cai) throw new Error("x");
        return resposta(200, RESUMO);
      },
    });
    const { rerender } = await render(tela(f, { atualizar: 0 }));
    await screen.findByText("Ana Modelo");
    cai = true;
    await rerender(tela(f, { atualizar: 1 }));
    await waitFor(() => expect(f).toHaveBeenCalledTimes(2));
    expect(screen.getByText("Ana Modelo")).toBeTruthy();
    expect(screen.queryByTestId("estado-erro")).toBeNull();
  });
});

describe("ficha: treinos", () => {
  it("lista os treinos em cartões, abre o treino do aluno e 'Ver mais' pede a próxima página", async () => {
    const aoAbrirTreino = jest.fn();
    const f = completo({
      [`GET ${B}/treinos?limite=10&antes_de=cursor-2`]: () => resposta(200, { atleta_id: 101, limite: 10, itens: [item(23)], proximo: null }),
    });
    await render(tela(f, { aoAbrirTreino }));
    await fireEvent.press(await screen.findByTestId("secao-treinos"));
    await screen.findByTestId("treino-21");
    await fireEvent.press(screen.getByTestId("treino-21"));
    expect(aoAbrirTreino).toHaveBeenCalledWith(21);
    await fireEvent.press(screen.getByTestId("ver-mais"));
    expect(await screen.findByTestId("treino-23")).toBeTruthy();
    expect(screen.queryByTestId("ver-mais")).toBeNull();
  });

  it("filtro por modalidade busca de novo com o filtro; vazio tem a frase", async () => {
    const f = completo({ [`GET ${B}/treinos?limite=10&modalidade=ciclismo`]: () => resposta(200, { atleta_id: 101, limite: 10, itens: [], proximo: null }) });
    await render(tela(f));
    await fireEvent.press(await screen.findByTestId("secao-treinos"));
    await screen.findByTestId("treino-21");
    await fireEvent.press(screen.getByTestId("chip-ciclismo"));
    expect(await screen.findByText("Nenhum treino com esses filtros.")).toBeTruthy();
    expect(screen.getByTestId("chip-ciclismo").props.accessibilityState.selected).toBe(true);
  });

  it("erro na lista: frase e 'Tentar de novo'; 404 vira a tela de conexão desfeita", async () => {
    await render(tela(completo({ [`GET ${B}/treinos?limite=10`]: () => resposta(500, {}) })));
    await fireEvent.press(await screen.findByTestId("secao-treinos"));
    expect(await screen.findByText("Não foi possível carregar. Tente de novo mais tarde.")).toBeTruthy();
    await render(tela(completo({ [`GET ${B}/treinos?limite=10`]: () => resposta(404, {}) })));
    await fireEvent.press(await screen.findByTestId("secao-treinos"));
    expect(await screen.findByText(TEXTO_DESFEITA)).toBeTruthy();
  });
});

describe("ficha: semana", () => {
  it("a semana-padrão em leitura, com o texto pronto de atualização", async () => {
    await render(tela(completo()));
    await fireEvent.press(await screen.findByTestId("secao-semana"));
    const itens = await screen.findByTestId("semana-itens");
    expect(within(itens).getByText("segunda")).toBeTruthy();
    expect(within(itens).getByText("Natação")).toBeTruthy();
    expect(within(itens).getByText("Corrida · Fartlek")).toBeTruthy();
    expect(screen.getByTestId("semana-atualizada").props.children).toBe("Atualizada em 01/03/26");
    expect(screen.queryByText(/Salvar|Editar|Mudar/)).toBeNull(); // somente leitura
  });

  it("sem semana: 'Ana ainda não montou a semana-padrão.'", async () => {
    await render(tela(completo({ [`GET ${B}/semana-padrao`]: () => resposta(200, { ...SEMANA, vigente: null }) })));
    await fireEvent.press(await screen.findByTestId("secao-semana"));
    expect(await screen.findByText("Ana ainda não montou a semana-padrão.")).toBeTruthy();
  });
});

describe("ficha: desfazer conexão (menu ⋯)", () => {
  it("o diálogo diz o que muda; 'Cancelar' não chama a API; 'Desfazer' apaga e avisa a rota com o nome", async () => {
    const aoDesfeita = jest.fn();
    const f = completo({ [`DELETE ${B}`]: () => resposta(204) });
    await render(tela(f, { aoDesfeita }));
    await fireEvent.press(await screen.findByTestId("mais"));
    await fireEvent.press(screen.getByTestId("desfazer-conexao"));
    expect(screen.getByText("Você deixa de ver os treinos de Ana Modelo. Para voltar a ver, a pessoa precisa aceitar um código novo.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("manter"));
    expect(f.mock.calls.some((c) => c[1]?.method === "DELETE")).toBe(false);
    await fireEvent.press(screen.getByTestId("mais"));
    await fireEvent.press(screen.getByTestId("desfazer-conexao"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(aoDesfeita).toHaveBeenCalledWith("Ana Modelo"));
  });

  it("404 ao desfazer (já estava desfeita) também leva à lista; erro mantém a ficha com a faixa", async () => {
    const aoDesfeita = jest.fn();
    await render(tela(completo({ [`DELETE ${B}`]: () => resposta(404, { detail: "atleta_nao_encontrado" }) }), { aoDesfeita }));
    await fireEvent.press(await screen.findByTestId("mais"));
    await fireEvent.press(screen.getByTestId("desfazer-conexao"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    await waitFor(() => expect(aoDesfeita).toHaveBeenCalled());
    const aoDesfeita2 = jest.fn();
    await render(tela(completo({ [`DELETE ${B}`]: () => resposta(500, {}) }), { aoDesfeita: aoDesfeita2 }));
    await fireEvent.press(await screen.findByTestId("mais"));
    await fireEvent.press(screen.getByTestId("desfazer-conexao"));
    await fireEvent.press(screen.getByTestId("confirmar"));
    expect(await screen.findByText("Não foi possível desfazer. Tente de novo.")).toBeTruthy();
    expect(aoDesfeita2).not.toHaveBeenCalled();
  });
});

describe("treino do aluno (leitura)", () => {
  const leitura = (f: typeof fetch) => (o: { baseUrl?: string; fetch?: typeof fetch }) => buscarTreinoDoAluno(1, 101, 21, { ...o, fetch: f });
  const treino = (f: typeof fetch, extra = {}) => <TelaTreino apiUrl="http://api.teste" atletaId={101} atividadeId={21} fetchFn={f} leitura={leitura(f)} aoVoltar={jest.fn()} {...extra} />;

  it("busca pela rota do professor e mostra o que o aluno respondeu, só leitura (sem editar, apagar nem corrigir transição)", async () => {
    const f = servidor({ [`GET ${B}/treinos/21`]: () => resposta(200, atividadesCheckin.comCheckin) });
    await render(treino(f));
    expect(await screen.findByText(/O que o aluno respondeu/)).toBeTruthy();
    expect(screen.getByText(/Comparado ao normal do aluno/)).toBeTruthy();
    expect(screen.getByTestId("cartao-checkin-leitura")).toBeTruthy();
    expect(screen.getByText("260 UA")).toBeTruthy();
    expect(screen.getByText(MARCADOR)).toBeTruthy(); // a observação só dentro do treino aberto
    for (const id of ["editar-checkin", "apagar-checkin", "fazer-checkin"]) expect(screen.queryByTestId(id)).toBeNull();
    expect(screen.queryByText(/Mudar o tipo|transição/i)).toBeNull();
    expect(screen.queryByText(/Evolução/)).toBeNull();
  });

  it("treino sem check-in: 'Sem check-in neste treino.'", async () => {
    const f = servidor({ [`GET ${B}/treinos/21`]: () => resposta(200, atividadesCheckin.semCheckin) });
    await render(treino(f));
    expect(await screen.findByText("Sem check-in neste treino.")).toBeTruthy();
  });

  it("treino que não existe (404 'atividade não encontrada'): não diz que a conexão foi desfeita", async () => {
    const f = servidor({ [`GET ${B}/treinos/21`]: () => resposta(404, { detail: "atividade não encontrada" }) });
    await render(treino(f));
    expect(await screen.findByText("Treino não encontrado")).toBeTruthy();
    expect(screen.queryByTestId("voltar-para-alunos")).toBeNull();
  });

  it("404 de aluno: 'Esta conexão foi desfeita.' e 'Voltar para Alunos'", async () => {
    const aoVoltar = jest.fn();
    const f = servidor({ [`GET ${B}/treinos/21`]: () => resposta(404, { detail: [{ type: "atleta_nao_encontrado" }] }) });
    await render(treino(f, { aoVoltar }));
    expect(await screen.findByText("Esta conexão foi desfeita.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("voltar-para-alunos"));
    expect(aoVoltar).toHaveBeenCalled();
  });
});
