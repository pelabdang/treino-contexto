import { codigoSoletrado, gerarConvite, NOME_DO_APP, textoParaCompartilhar } from "../src/convites/api";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const fetchCom = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;
const base = { baseUrl: "http://api.teste" };
const CRIADO = { convite_id: 5, codigo: "K7M2-9QXD", expira_em: "2099-12-01T14:20:00", expira_texto: "Vale até 01/12, 11:20" };

describe("gerar convite", () => {
  it("POST com a etiqueta aparada e cortada em 40; sem etiqueta, corpo vazio", async () => {
    const f = fetchCom(201, CRIADO);
    const r = await gerarConvite(7, "  Ana  ", { ...base, fetch: f });
    expect(r).toEqual({ ok: true, dados: CRIADO });
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/7/convites");
    expect(f.mock.calls[0][1]?.method).toBe("POST");
    expect(JSON.parse(String(f.mock.calls[0][1]?.body))).toEqual({ etiqueta: "Ana" });
    await gerarConvite(7, "   ", { ...base, fetch: f });
    expect(JSON.parse(String(f.mock.calls[1][1]?.body))).toEqual({});
    await gerarConvite(7, "x".repeat(60), { ...base, fetch: f });
    expect(JSON.parse(String(f.mock.calls[2][1]?.body)).etiqueta).toHaveLength(40);
  });
  it("o código nunca vai no caminho", async () => {
    const f = fetchCom(201, CRIADO);
    await gerarConvite(7, "Ana", { ...base, fetch: f });
    expect(String(f.mock.calls[0][0])).not.toMatch(/K7M2/);
  });
  it("409 é o limite de abertos; 404 é sem acesso; 429 traz o texto pronto; 500 é servidor", async () => {
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(409, { detail: [{ type: "limite_de_convites_abertos" }] }) })).toEqual({ ok: false, erro: { tipo: "limite_abertos" } });
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(404, {}) })).toEqual({ ok: false, erro: { tipo: "sem_acesso" } });
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(429, { detail: "x", espere_s: 720, espere_texto: "Tente de novo em 12 minutos." }) })).toEqual({
      ok: false,
      erro: { tipo: "muitos_por_hora", espere: "Tente de novo em 12 minutos." },
    });
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(429, {}) })).toEqual({ ok: false, erro: { tipo: "muitos_por_hora", espere: undefined } });
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(500, {}) })).toEqual({ ok: false, erro: { tipo: "servidor" } });
  });
  it("201 sem o texto da validade também é resposta perdida (o app não formata data)", async () => {
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(201, { convite_id: 5, codigo: "K7M2-9QXD", expira_em: "2099-12-01T14:20:00" }) })).toEqual({ ok: false, erro: { tipo: "resposta_perdida" } });
  });
  it("201 sem o código é resposta perdida; queda de rede é rede", async () => {
    expect(await gerarConvite(7, "", { ...base, fetch: fetchCom(201, {}) })).toEqual({ ok: false, erro: { tipo: "resposta_perdida" } });
    const f = jest.fn(async () => {
      throw new Error("x");
    }) as unknown as typeof fetch;
    expect(await gerarConvite(7, "", { ...base, fetch: f })).toEqual({ ok: false, erro: { tipo: "rede" } });
  });
});

describe("textos", () => {
  it("compartilhar: a frase da spec com o nome do app e a validade, sem etiqueta", () => {
    expect(NOME_DO_APP).toBe("Pulso");
    expect(textoParaCompartilhar("K7M2-9QXD", "Vale até 30/11, 14:20")).toBe("Seu código para conectar ao meu acompanhamento no Pulso: K7M2-9QXD. Vale até 30/11, 14:20.");
  });
  it("leitor de tela: caractere a caractere", () => {
    expect(codigoSoletrado("K7M2-9QXD")).toBe("K, 7, M, 2, 9, Q, X, D");
  });
});
