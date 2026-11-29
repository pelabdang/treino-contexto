import { render, screen } from "@testing-library/react-native";

import { ChatNoInicio } from "../src/componentes/ChatNoInicio";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));

const nada = () => undefined;

describe("ChatNoInicio: fileira de perguntas prontas (#631 item 6)", () => {
  it("rola na horizontal, tem nome para o leitor de tela e mantém o toque com o teclado aberto", async () => {
    await render(<ChatNoInicio aoAbrirChat={nada} aoPerguntar={nada} aoAbrirConversas={nada} perguntas={["Como foi minha natação de quinta?", "Meu pace nos tiros?"]} />);
    const fileira = screen.getByTestId("inicio-prontas");
    expect(fileira.props.horizontal).toBe(true);
    expect(fileira.props.accessibilityLabel).toBe("Perguntas sugeridas");
    expect(fileira.props.keyboardShouldPersistTaps).toBe("handled");
  });

  it("cada pergunta é um botão (alcançável por Tab e pelo leitor)", async () => {
    await render(<ChatNoInicio aoAbrirChat={nada} aoPerguntar={nada} aoAbrirConversas={nada} perguntas={["A?", "B?"]} />);
    expect(screen.getAllByRole("button", { name: /^[AB]\?$/ })).toHaveLength(2);
  });
});
