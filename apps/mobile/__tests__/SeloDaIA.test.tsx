// O selo "DA IA" é o mesmo no cartão do atleta e no bloco do professor: mesmo ícone, mesmo tamanho, mesma fonte (#804). Dado sintético.
import { render, screen } from "@testing-library/react-native";
import { StyleSheet } from "react-native";

import { BlocoDaIAParaProfessor } from "../src/componentes/BlocoDaIAParaProfessor";
import { CartaoFeedbackAluno } from "../src/componentes/CartaoFeedbackAluno";
import { SeloDaIA } from "../src/componentes/SeloDaIA";
import { fonte, tamanho } from "../src/tema";

jest.mock("@expo/vector-icons", () => {
  const { Text } = require("react-native");
  return { MaterialIcons: ({ name, size }: { name: string; size: number }) => <Text testID={`icone-${name}`}>{`${size}`}</Text> };
});

describe("SeloDaIA", () => {
  it("ícone auto-awesome no tamanho médio e a palavra em sobretítulo", async () => {
    await render(<SeloDaIA />);
    expect(screen.getByTestId("icone-auto-awesome").props.children).toBe(String(tamanho.iconeMedio));
    expect(StyleSheet.flatten(screen.getByText("DA IA").props.style).fontSize).toBe(fonte.sobretitulo.fontSize);
    expect(screen.getByLabelText("Gerado pela IA")).toBeTruthy();
  });

  it("o bloco do professor usa o mesmo selo", async () => {
    await render(<BlocoDaIAParaProfessor feedback={{ estado: "pronto", texto: "Texto da IA.", origem_texto: "ia", rodape_texto: null, mensagem: null, motivo: null } as never} />);
    expect(screen.getByTestId("icone-auto-awesome").props.children).toBe(String(tamanho.iconeMedio));
    expect(screen.getByText("DA IA")).toBeTruthy();
  });

  it("o cartão do atleta usa o mesmo selo", async () => {
    const ia = { estado: "pronto", texto: "Texto da IA.", origem_texto: "ia", rodape_texto: null, mensagem: null, motivo: null } as never;
    await render(<CartaoFeedbackAluno professores={[]} ia={ia} gerar={jest.fn()} convite={null as never} />);
    expect(screen.getByText("DA IA")).toBeTruthy();
    expect(screen.getAllByTestId("icone-auto-awesome").some((i) => i.props.children === String(tamanho.iconeMedio))).toBe(true);
  });
});
