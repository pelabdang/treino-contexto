import { aceitarConvite, classificarErro, codigoCompleto, consultarConvite, formatarCodigo, normalizarCodigo } from "../src/conexoes/api";
import { consultaGuardada, deixarAviso, guardarConsulta, limparConsulta, limparTudo, tirarAviso } from "../src/conexoes/passagem";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const fetchCom = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;
const base = { baseUrl: "http://api.teste" };
const CONSULTA = { professor: { nome: "Carlos Exemplo" }, termo: { versao: "termo@1", provisorio: true, texto: "t", escopo: { ve: ["a"], nao_ve: ["b"] } } };

describe("código digitado", () => {
  it("ignora hífen, espaço e minúsculas e corta em 8", () => {
    expect(normalizarCodigo(" k7m2 - 9qxd ")).toBe("K7M29QXD");
    expect(normalizarCodigo("K7M29QXDZZZ")).toBe("K7M29QXD");
    expect(formatarCodigo("K7M2")).toBe("K7M2");
    expect(formatarCodigo("K7M29")).toBe("K7M2-9");
    expect(formatarCodigo("K7M29QXD")).toBe("K7M2-9QXD");
  });
  it("só está completo com 8 caracteres", () => {
    expect(codigoCompleto("K7M2-9QX")).toBe(false);
    expect(codigoCompleto("k7m2 9qxd")).toBe(true);
  });
});

describe("chamadas do contrato da ADR 0018 (item 8)", () => {
  it("consulta: POST com o código só no corpo, nunca no caminho", async () => {
    const f = fetchCom(200, CONSULTA);
    const r = await consultarConvite(3, "k7m2-9qxd", { ...base, fetch: f });
    expect(r).toEqual({ ok: true, dados: CONSULTA });
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/atletas/3/convites/consulta");
    expect(String(f.mock.calls[0][0])).not.toMatch(/K7M2/i);
    expect(f.mock.calls[0][1]?.method).toBe("POST");
    expect(JSON.parse(String(f.mock.calls[0][1]?.body))).toEqual({ codigo: "K7M29QXD" });
  });
  it("aceite: POST com o código e a versão do termo lida", async () => {
    const f = fetchCom(201, { professor_id: 11 });
    const r = await aceitarConvite(3, "K7M29QXD", "termo@1", { ...base, fetch: f });
    expect(r.ok).toBe(true);
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/atletas/3/conexoes");
    expect(JSON.parse(String(f.mock.calls[0][1]?.body))).toEqual({ codigo: "K7M29QXD", termo_versao: "termo@1" });
  });
  it("queda de rede vira erro de rede, sem lançar", async () => {
    const f = jest.fn(async () => {
      throw new Error("x");
    }) as unknown as typeof fetch;
    expect(await consultarConvite(1, "K7M29QXD", { ...base, fetch: f })).toEqual({ ok: false, erro: { tipo: "rede" } });
  });
  it("200 sem corpo legível é erro do servidor", async () => {
    const f = jest.fn(async () => ({ ok: true, status: 200, json: async () => Promise.reject(new Error("vazio")) }) as unknown as Response) as unknown as typeof fetch;
    expect(await consultarConvite(1, "K7M29QXD", { ...base, fetch: f })).toEqual({ ok: false, erro: { tipo: "servidor" } });
  });
});

describe("tradução dos erros", () => {
  it("404 é sempre convite_invalido, qualquer que seja o corpo (resposta uniforme)", () => {
    expect(classificarErro(404, { detail: "convite_invalido" })).toEqual({ tipo: "convite_invalido" });
    expect(classificarErro(404, null)).toEqual({ tipo: "convite_invalido" });
    expect(classificarErro(404, { detail: "não encontrado" })).toEqual({ tipo: "convite_invalido" });
  });
  it("429 traz o texto pronto da API, no corpo ou em detail, e tolera a falta dele", () => {
    expect(classificarErro(429, { detail: "x", espere_s: 600, espere_texto: "Tente de novo em 10 minutos." })).toEqual({ tipo: "muitas_tentativas", espere: "Tente de novo em 10 minutos." });
    expect(classificarErro(429, { detail: { espere_texto: "daqui a pouco" } })).toEqual({ tipo: "muitas_tentativas", espere: "daqui a pouco" });
    expect(classificarErro(429, { detail: "x", espere_texto: "  " })).toEqual({ tipo: "muitas_tentativas", espere: undefined });
    expect(classificarErro(429, undefined)).toEqual({ tipo: "muitas_tentativas", espere: undefined });
  });
  it("409 distingue ja_conectado de termo_desatualizado nos formatos de corpo comuns", () => {
    expect(classificarErro(409, { detail: "ja_conectado" })).toEqual({ tipo: "ja_conectado" });
    expect(classificarErro(409, { detail: { codigo: "ja_conectado" } })).toEqual({ tipo: "ja_conectado" });
    expect(classificarErro(409, { codigo: "termo_desatualizado" })).toEqual({ tipo: "termo_desatualizado" });
    expect(classificarErro(409, { detail: [{ type: "termo_desatualizado" }] })).toEqual({ tipo: "termo_desatualizado" });
  });
  it("409 desconhecido, 422 e 500 são erro do servidor", () => {
    expect(classificarErro(409, { detail: "outra coisa" })).toEqual({ tipo: "servidor" });
    expect(classificarErro(422, {})).toEqual({ tipo: "servidor" });
    expect(classificarErro(500, {})).toEqual({ tipo: "servidor" });
  });
});

describe("passagem entre as telas (só em memória)", () => {
  beforeEach(limparTudo);
  it("guarda e limpa a consulta", () => {
    expect(consultaGuardada()).toBeNull();
    guardarConsulta("K7M29QXD", CONSULTA);
    expect(consultaGuardada()).toEqual({ codigo: "K7M29QXD", consulta: CONSULTA });
    limparConsulta();
    expect(consultaGuardada()).toBeNull();
  });
  it("o aviso é lido uma vez só", () => {
    deixarAviso({ tipo: "venceu" });
    expect(tirarAviso()).toEqual({ tipo: "venceu" });
    expect(tirarAviso()).toBeNull();
  });
});
