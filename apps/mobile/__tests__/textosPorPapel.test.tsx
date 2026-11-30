// Textos fixos do app por papel (achados da QA da Meta 16, #711): no que o professor vê, nada de segunda pessoa ("o seu", "seus"); o atleta continua como sempre.
import type { Atividade, SerieCarga } from "@treino/api-client";
import { render, screen } from "@testing-library/react-native";

import { atividades } from "../__fixtures__/atividades";
import { atividadesCheckin } from "../__fixtures__/checkin";
import { CartaoCargaForma } from "../src/componentes/CartaoCargaForma";
import { CartaoCheckinLeitura } from "../src/componentes/CartaoCheckinLeitura";
import { CartaoNormal, NOTA_NORMAL, NOTA_NORMAL_PROFESSOR } from "../src/componentes/CartaoNormal";
import { CartaoQuinzena } from "../src/componentes/CartaoQuinzena";
import { TelaTreino } from "../src/componentes/TelaTreino";
import { buscarTreinoDoAluno } from "../src/ficha/api";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

const SEGUNDA_PESSOA = /\b(seu|sua|seus|suas|você)\b/i;
const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const semDados: SerieCarga = { atleta_id: 1, aviso: null, dias: [], frase_forma: null, periodo: null, totais: {} as SerieCarga["totais"], versao: "serie_carga@2", versao_carga: "carga@2" };

describe("cartão da quinzena", () => {
  it("'aprendendo': o atleta lê 'o seu ritmo' e o professor lê 'o ritmo do aluno'", async () => {
    await render(<CartaoQuinzena serie={semDados} />);
    expect(screen.getByText("Ainda estamos aprendendo o seu ritmo. Com mais treinos, o gráfico aparece aqui.")).toBeTruthy();
    await render(<CartaoQuinzena serie={semDados} paraProfessor titulo="Últimos 14 dias" />);
    expect(screen.getByText("Ainda estamos aprendendo o ritmo do aluno. Com mais treinos, o gráfico aparece aqui.")).toBeTruthy();
  });
});

describe("cartão 'Comparado com o normal'", () => {
  const aprendendo = { ...atividades.ok.linha_base!, metricas: [{ ...atividades.ok.linha_base!.metricas[0], estado: "aprendendo" as const }, { ...atividades.ok.linha_base!.metricas[1], estado: "fora" as const }] };

  it("atleta: 'seu normal'; professor: 'normal do aluno' no título, nas palavras e na nota", async () => {
    await render(<CartaoNormal linhaBase={atividades.ok.linha_base} />);
    expect(screen.getByText("Comparado com o seu normal")).toBeTruthy();
    expect(screen.getAllByText("Dentro do seu normal").length).toBeGreaterThan(0);
    expect(screen.getByText(NOTA_NORMAL)).toBeTruthy();
    await render(<CartaoNormal linhaBase={atividades.ok.linha_base} paraProfessor />);
    expect(screen.getByText("Comparado com o normal do aluno")).toBeTruthy();
    expect(screen.getAllByText("Dentro do normal do aluno").length).toBeGreaterThan(0);
    expect(screen.getByText(NOTA_NORMAL_PROFESSOR)).toBeTruthy();
    expect(screen.queryByText("Comparado com o seu normal")).toBeNull();
  });

  it("professor: as palavras de 'aprendendo' e 'fora' também são neutras", async () => {
    await render(<CartaoNormal linhaBase={aprendendo} paraProfessor />);
    expect(screen.getByText("Aprendendo o normal do aluno")).toBeTruthy();
    expect(screen.getByText("Fora do normal do aluno")).toBeTruthy();
    expect(screen.queryByText(/o seu normal/)).toBeNull();
  });
});

describe("cartão de carga e forma", () => {
  it("a nota do rodapé: 'dos seus treinos' para o atleta, 'do aluno' para o professor", async () => {
    await render(<CartaoCargaForma carga={atividades.ok.carga} forma={atividades.ok.forma_do_dia} />);
    expect(screen.getByText("Estimativas a partir dos seus treinos. Não são medidas e não são diagnóstico.")).toBeTruthy();
    await render(<CartaoCargaForma carga={atividades.ok.carga} forma={atividades.ok.forma_do_dia} paraProfessor />);
    expect(screen.getByText("Estimativas a partir dos treinos do aluno. Não são medidas e não são diagnóstico.")).toBeTruthy();
  });
});

describe("check-in em leitura", () => {
  it("'Registrado depois' aparece quando a API manda `tardio`, como no treino do atleta; sem ele, não", async () => {
    const tardio = { ...atividadesCheckin.comCheckin, checkin: { ...atividadesCheckin.comCheckin.checkin!, tardio: true } } as Atividade;
    await render(<CartaoCheckinLeitura atividade={tardio} />);
    expect(screen.getByTestId("registrado-depois")).toBeTruthy();
    expect(screen.getByText("Registrado depois")).toBeTruthy();
    await render(<CartaoCheckinLeitura atividade={atividadesCheckin.comCheckin} />);
    expect(screen.queryByTestId("registrado-depois")).toBeNull();
  });
});

describe("treino aberto pelo professor (ficha)", () => {
  const f = (corpo: Atividade) => jest.fn(async () => resposta(200, corpo)) as unknown as typeof fetch;
  const treino = (corpo: Atividade) => {
    const fetchFn = f(corpo);
    return <TelaTreino apiUrl="http://api.teste" atletaId={101} atividadeId={21} fetchFn={fetchFn} leitura={(o) => buscarTreinoDoAluno(1, 101, 21, { ...o, fetch: fetchFn })} aoVoltar={jest.fn()} />;
  };

  it("nenhum texto fixo do app em segunda pessoa nos cartões de normal, carga e forma", async () => {
    await render(treino({ ...atividadesCheckin.comCheckin, linha_base: atividades.ok.linha_base, forma_do_dia: atividades.ok.forma_do_dia, carga: atividades.ok.carga } as Atividade));
    await screen.findByTestId("cartao-normal");
    expect(screen.getByText("Comparado com o normal do aluno")).toBeTruthy();
    expect(screen.getByText(NOTA_NORMAL_PROFESSOR)).toBeTruthy();
    expect(screen.getByText("Estimativas a partir dos treinos do aluno. Não são medidas e não são diagnóstico.")).toBeTruthy();
    expect(screen.queryByText(/o seu normal|seu histórico|seus treinos|o seu ritmo/)).toBeNull();
    for (const t of [NOTA_NORMAL_PROFESSOR, "Comparado com o normal do aluno"]) expect(t).not.toMatch(SEGUNDA_PESSOA);
  });

  it("o mesmo treino aberto pelo atleta continua em segunda pessoa", async () => {
    const fetchFn = f(atividades.ok);
    await render(<TelaTreino apiUrl="http://api.teste" atletaId={1} atividadeId={101} fetchFn={fetchFn} aoVoltar={jest.fn()} />);
    await screen.findByTestId("cartao-normal");
    expect(screen.getByText("Comparado com o seu normal")).toBeTruthy();
    expect(screen.getByText(NOTA_NORMAL)).toBeTruthy();
  });

  it("treino com check-in registrado depois mostra o selo", async () => {
    await render(treino({ ...atividadesCheckin.comCheckin, checkin: { ...atividadesCheckin.comCheckin.checkin!, tardio: true } } as Atividade));
    expect(await screen.findByTestId("registrado-depois")).toBeTruthy();
  });
});
