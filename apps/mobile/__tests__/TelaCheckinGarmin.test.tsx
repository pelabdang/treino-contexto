// Check-in com a sugestão do Garmin (#794, spec docs/design/telas/checkin.md). Fixtures inventadas.
import { fireEvent, render, screen } from "@testing-library/react-native";
import type { Atividade } from "@treino/api-client";

import { TelaCheckin } from "../src/componentes/TelaCheckin";
import { sugestaoGarmin } from "../src/checkin/escala";
import { atividadesCheckin, sugestaoGarminExemplo } from "../__fixtures__/checkin";

jest.mock("@expo/vector-icons", () => {
  const { Text } = require("react-native");
  return { MaterialIcons: ({ name, size }: { name: string; size: number }) => <Text>{`${name}:${size}`}</Text> };
});

jest.setTimeout(20000);

function servidor(atividade: Atividade, put: { status: number } | Error = { status: 200 }) {
  const ok = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
  return jest.fn(async (_url: unknown, init?: RequestInit) => {
    if ((init?.method ?? "GET") === "PUT") {
      if (put instanceof Error) throw put;
      if (put.status !== 200) return ok(put.status, { detail: [{ type: "value_error" }] });
      const e = JSON.parse(String(init?.body));
      return ok(200, { ...e, atividade_id: 101, pse_texto: String(e.pse), sensacao_texto: "Bem", atalhos: [], versao: "checkin@1", registrado_em: "", atualizado_em: "", tardio: false });
    }
    return ok(200, atividade);
  }) as unknown as typeof fetch & jest.Mock;
}
const puts = (f: jest.Mock) => f.mock.calls.filter((c) => c[1]?.method === "PUT");

async function abrir(f: typeof fetch) {
  await render(<TelaCheckin apiUrl="http://api.teste" atletaId={1} atividadeId={101} fetchFn={f} aoVoltar={jest.fn()} aoConcluir={jest.fn()} />);
}

describe("check-in com sugestão do Garmin", () => {
  it("sem sugestão: a tela é a de hoje", async () => {
    await abrir(servidor(atividadesCheckin.semCheckin));
    await screen.findByText("Qual foi o esforço do treino?");
    expect(screen.queryByTestId("confirmar-checkin")).toBeNull();
    expect(screen.queryByText("watch:16")).toBeNull();
  });

  it("com as duas: tela única preenchida, marcas com ícone watch e texto da API, nada gravado ao abrir", async () => {
    const f = servidor(atividadesCheckin.garmin);
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    expect(screen.getAllByText("Confirmar check-in").length).toBeGreaterThan(0);
    expect(screen.getByTestId("resumo-pse").props.children).toBe("7 · muito difícil");
    expect(screen.getByTestId("resumo-sensacao").props.children).toBe("Bem");
    expect(screen.getByTestId("marca-pse")).toBeTruthy();
    expect(screen.getByTestId("marca-sensacao")).toBeTruthy();
    expect(screen.getAllByText("do Garmin")).toHaveLength(2);
    expect(screen.getAllByText("watch:16")).toHaveLength(2);
    expect(screen.queryByText("Pergunta 1 de 3")).toBeNull();
    expect(screen.getByText("Escolha a observação ou Nada a relatar para confirmar.")).toBeTruthy();
    expect(screen.getByTestId("confirmar-checkin").props.accessibilityState.disabled).toBe(true);
    expect(puts(f)).toHaveLength(0);
  });

  it("dois toques: Nada a relatar não grava; só Confirmar grava, com os valores do Garmin", async () => {
    const f = servidor(atividadesCheckin.garmin);
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByTestId("nada-a-relatar"));
    expect(puts(f)).toHaveLength(0);
    expect(screen.getByTestId("nada-a-relatar").props.accessibilityState.checked).toBe(true);
    expect(screen.getByText("Toque em Confirmar check-in para guardar.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText("Check-in salvo");
    expect(puts(f)).toHaveLength(1);
    expect(JSON.parse(puts(f)[0][1].body)).toEqual({ pse: 7, sensacao: 4, nada_a_relatar: true, atalhos: [], texto: null });
    // a origem não é gravada
    expect(Object.keys(JSON.parse(puts(f)[0][1].body)).sort()).toEqual(["atalhos", "nada_a_relatar", "pse", "sensacao", "texto"]);
  });

  it("com um atalho: Confirmar envia os valores e o atalho", async () => {
    const f = servidor(atividadesCheckin.garmin);
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByTestId("atalho-dor"));
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText("Check-in salvo");
    expect(JSON.parse(puts(f)[0][1].body)).toMatchObject({ pse: 7, sensacao: 4, atalhos: ["dor"], nada_a_relatar: false });
  });

  it("leitor de tela: o resumo do bloco é lido uma vez, com a sugestão", async () => {
    await abrir(servidor(atividadesCheckin.garmin));
    await screen.findByTestId("confirmar-checkin");
    expect(screen.getByLabelText("Esforço (PSE), sugestão do Garmin: 7, muito difícil")).toBeTruthy();
    expect(screen.getByLabelText("Sensação, sugestão do Garmin: bem")).toBeTruthy();
  });

  it("muda a PSE: vale a escolhida, a marca daquele bloco some e a outra fica; o PUT leva o mudado", async () => {
    const f = servidor(atividadesCheckin.garmin);
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByTestId("mudar-pse"));
    expect(screen.getByTestId("pse-7").props.accessibilityState.checked).toBe(true);
    await fireEvent.press(screen.getByTestId("pse-5"));
    expect(screen.getByTestId("resumo-pse").props.children).toBe("5 · difícil");
    expect(screen.queryByTestId("marca-pse")).toBeNull();
    expect(screen.getByTestId("marca-sensacao")).toBeTruthy();
    expect(screen.getByLabelText("Esforço (PSE): 5, difícil")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("nada-a-relatar"));
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText("Check-in salvo");
    expect(JSON.parse(puts(f)[0][1].body)).toMatchObject({ pse: 5, sensacao: 4 });
  });

  it("escolher o mesmo número também tira a marca; sensação idem", async () => {
    await abrir(servidor(atividadesCheckin.garmin));
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByTestId("mudar-pse"));
    await fireEvent.press(screen.getByTestId("pse-7"));
    expect(screen.queryByTestId("marca-pse")).toBeNull();
    await fireEvent.press(screen.getByTestId("mudar-sensacao"));
    await fireEvent.press(screen.getByTestId("sensacao-4"));
    expect(screen.queryByTestId("marca-sensacao")).toBeNull();
    expect(screen.queryByText("do Garmin")).toBeNull();
  });

  it("só PSE: a sensação abre aberta, sem valor marcado; ao escolher vira resumo sem marca", async () => {
    const f = servidor(atividadesCheckin.garminSoPse);
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    expect(screen.getByTestId("marca-pse")).toBeTruthy();
    expect(screen.queryByTestId("marca-sensacao")).toBeNull();
    expect(screen.getByTestId("sensacao-4").props.accessibilityState.checked).toBe(false);
    expect(screen.getByText("Escolha o esforço e a sensação para confirmar.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("sensacao-2"));
    expect(screen.getByTestId("resumo-sensacao").props.children).toBe("Mal");
    expect(screen.queryByTestId("marca-sensacao")).toBeNull();
    await fireEvent.press(screen.getByTestId("nada-a-relatar"));
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText("Check-in salvo");
    expect(JSON.parse(puts(f)[0][1].body)).toMatchObject({ pse: 7, sensacao: 2 });
  });

  it("só sensação: a PSE abre aberta, sem valor marcado", async () => {
    const f = servidor(atividadesCheckin.garminSoSensacao);
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    expect(screen.getByTestId("marca-sensacao")).toBeTruthy();
    expect(screen.queryByTestId("marca-pse")).toBeNull();
    expect(screen.getByTestId("pse-7").props.accessibilityState.checked).toBe(false);
    await fireEvent.press(screen.getByTestId("pse-6"));
    expect(screen.getByTestId("resumo-pse").props.children).toBe("6");
    await fireEvent.press(screen.getByTestId("nada-a-relatar"));
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText("Check-in salvo");
    expect(JSON.parse(puts(f)[0][1].body)).toMatchObject({ pse: 6, sensacao: 4 });
  });

  it("texto vazio: a marca some, o valor fica e o leitor ainda ouve 'sugestão'", async () => {
    await abrir(servidor(atividadesCheckin.garminTextoVazio));
    await screen.findByTestId("confirmar-checkin");
    expect(screen.queryByTestId("marca-pse")).toBeNull();
    expect(screen.queryByText("watch:16")).toBeNull();
    expect(screen.getByTestId("resumo-pse").props.children).toBe("7 · muito difícil");
    expect(screen.getByLabelText("Esforço (PSE), sugestão: 7, muito difícil")).toBeTruthy();
  });

  it("erro ao confirmar: aviso, respostas e marcas continuam e o botão volta a ligar", async () => {
    const f = servidor(atividadesCheckin.garmin, new Error("rede"));
    await abrir(f);
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByTestId("mudar-pse"));
    await fireEvent.press(screen.getByTestId("pse-5"));
    await fireEvent.press(screen.getByTestId("atalho-calor"));
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText(/Não foi possível falar com o servidor/);
    expect(screen.getByTestId("resumo-pse").props.children).toBe("5 · difícil");
    expect(screen.getByTestId("marca-sensacao")).toBeTruthy();
    expect(screen.queryByTestId("marca-pse")).toBeNull();
    expect(screen.getByTestId("atalho-calor").props.accessibilityState.checked).toBe(true);
    expect(screen.getByTestId("confirmar-checkin").props.accessibilityState.disabled).toBe(false);
    expect(puts(f)).toHaveLength(1);
  });

  it("422 ao confirmar também mantém tudo", async () => {
    await abrir(servidor(atividadesCheckin.garmin, { status: 422 }));
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByTestId("nada-a-relatar"));
    await fireEvent.press(screen.getByTestId("confirmar-checkin"));
    await screen.findByText(/não foi aceito/);
    expect(screen.getByTestId("marca-pse")).toBeTruthy();
  });

  it("multiesporte: com pse_sugerida e sugestão, vale só a pse_sugerida (passo a passo de hoje)", async () => {
    await abrir(servidor(atividadesCheckin.garminEPseSugerida));
    await screen.findByText("Qual foi o esforço do treino?");
    expect(screen.getByTestId("pse-sugerida")).toBeTruthy();
    expect(screen.queryByTestId("confirmar-checkin")).toBeNull();
    expect(screen.queryByText("do Garmin")).toBeNull();
  });

  it("sugestão com valores fora da escala ou sem nenhum valor vira sem sugestão", () => {
    const a = (s: unknown) => sugestaoGarmin({ sugestao_garmin: s as never, pse_sugerida: null });
    expect(a(null)).toBeNull();
    expect(a({ ...sugestaoGarminExemplo, pse: 11, sensacao: 9 })).toBeNull();
    expect(a({ ...sugestaoGarminExemplo, pse: null, sensacao: null })).toBeNull();
    expect(a({ ...sugestaoGarminExemplo, pse: 11 })?.pse).toBeNull();
  });

  it("Voltar sem confirmar não grava nada", async () => {
    const f = servidor(atividadesCheckin.garmin);
    const aoVoltar = jest.fn();
    await render(<TelaCheckin apiUrl="http://api.teste" atletaId={1} atividadeId={101} fetchFn={f} aoVoltar={aoVoltar} />);
    await screen.findByTestId("confirmar-checkin");
    await fireEvent.press(screen.getByLabelText("Voltar"));
    expect(aoVoltar).toHaveBeenCalled();
    expect(puts(f)).toHaveLength(0);
  });
});
