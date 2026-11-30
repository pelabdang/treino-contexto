// Rotas do check-in sem prazo (#727): a linha "N treinos sem check-in" da aba Treinos abre a lista "Sem check-in".
import { fireEvent, render, screen } from "@testing-library/react-native";

import { ComSessao } from "../__fixtures__/sessaoFalsa";
import Treinos from "../src/app/(app)/(abas)/treinos";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(20000);

jest.mock("expo-router", () => ({
  useFocusEffect: (cb: () => void) => require("react").useEffect(cb, [cb]),
  useLocalSearchParams: () => ({}),
  router: { push: jest.fn(), navigate: jest.fn(), replace: jest.fn() },
}));
import { router as mockRouter } from "expo-router";

describe("aba Treinos: linha sem check-in", () => {
  const original = globalThis.fetch;
  afterEach(() => {
    globalThis.fetch = original;
    jest.clearAllMocks();
  });
  it("abre /checkins-pendentes (a lista 'Sem check-in')", async () => {
    globalThis.fetch = jest.fn(async () => ({ ok: true, status: 200, json: async () => ({ atleta_id: 1, limite: 20, itens: [], proximo: null, sem_checkin_total: 3, sem_checkin_texto: "3 treinos sem check-in" }) }) as Response) as unknown as typeof fetch;
    await render(<ComSessao><Treinos /></ComSessao>);
    await fireEvent.press(await screen.findByTestId("linha-sem-checkin"));
    expect(mockRouter.push).toHaveBeenCalledWith("/checkins-pendentes");
  });
});
