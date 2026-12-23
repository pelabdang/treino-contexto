// #868: com a fonte do sistema grande, o número do "Esta semana" fica numa linha só e encolhe, e os rótulos das abas ficam numa linha, sem se sobrepor.
// O `fontScale` real só se confere no celular; aqui se conferem as propriedades que o celular usa e os tetos que a captura a 2x repete.
import { render, screen } from "@testing-library/react-native";

import { BarraDeAbas, ABAS_ATLETA, TETO_ROTULO_ABA } from "../src/componentes/BarraDeAbas";
import { BlocoSemana, TETO_NUMERO_HEROI, TETO_ROTULO_DIA } from "../src/componentes/BlocoSemana";

// eslint-disable-next-line @typescript-eslint/no-require-imports
const { TETOS_DE_FONTE } = require("../scripts/capturas-lib.js");

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));

const cartao = {
  id: "esta_semana", rotulo: "Esta semana", valor: "3 treinos", apoio: "2 h 37 min", apoio_curto: "2 h 37 min", comparacao_texto: null,
  rotulo_acessivel: "Esta semana, 3 treinos", destino: { tela: "semana_padrao" }, dias: [],
} as never;

describe("teto da fonte do sistema (#868)", () => {
  it("o número do herói: uma linha, encolhe até a metade e a fonte do sistema para em 1,3", async () => {
    await render(<BlocoSemana cartao={cartao} heroi aoAbrir={jest.fn()} />);
    const t = screen.getByTestId("semana-valor");
    expect(t.props.numberOfLines).toBe(1);
    expect(t.props.adjustsFontSizeToFit).toBe(true);
    expect(t.props.minimumFontScale).toBe(0.5);
    expect(t.props.maxFontSizeMultiplier).toBe(1.3);
    expect(t.props.children).toBe("3 treinos"); // o texto vem da API, inteiro
  });

  it("os rótulos das abas: uma linha, encolhem até 70% e a fonte do sistema para em 1,2", async () => {
    await render(<BarraDeAbas abas={ABAS_ATLETA} ativa="index" aoEscolher={jest.fn()} lateral={false} />);
    for (const a of ABAS_ATLETA) {
      const rotulo = screen.getByText(a.rotulo);
      expect(rotulo.props.numberOfLines).toBe(1);
      expect(rotulo.props.adjustsFontSizeToFit).toBe(true);
      expect(rotulo.props.minimumFontScale).toBe(0.7);
      expect(rotulo.props.maxFontSizeMultiplier).toBe(1.2);
    }
  });

  it("os rótulos dos 7 dias: uma linha, encolhem e a fonte do sistema para em 1,2", async () => {
    const dias = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"].map((rotulo) => ({ rotulo, estado: "futuro", modalidades: [], rotulo_acessivel: rotulo }));
    await render(<BlocoSemana cartao={{ ...(cartao as object), dias } as never} heroi aoAbrir={jest.fn()} />);
    const r = screen.getByText("seg");
    expect(r.props.numberOfLines).toBe(1);
    expect(r.props.adjustsFontSizeToFit).toBe(true);
    expect(r.props.maxFontSizeMultiplier).toBe(1.2);
  });

  it("a captura a 2x usa os mesmos tetos do app", () => {
    const por = Object.fromEntries(TETOS_DE_FONTE.map((t: { seletor: string; teto: number }) => [t.seletor, t.teto]));
    expect(por['[data-testid="semana-valor"]']).toBe(TETO_NUMERO_HEROI);
    expect(por['[data-testid^="aba-"]']).toBe(TETO_ROTULO_ABA);
    expect(por['[data-testid^="dia-"]']).toBe(TETO_ROTULO_DIA);
  });
});
