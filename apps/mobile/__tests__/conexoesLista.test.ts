import { buscarConexoes, buscarTermoAtual, cartoes, desconectar, type Vinculo } from "../src/conexoes/lista";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const fetchCom = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;
const base = { baseUrl: "http://api.teste" };
const SEU = { texto: "Carlos vê seus treinos e check-ins", rotulo_falado: "Carlos Exemplo vê seus treinos e check-ins. Abre suas conexões.", quantidade: 1, acao: null };
const v = (id: number, estado: Vinculo["estado"]): Vinculo => ({
  professor_id: id,
  nome: `Professor ${id}`,
  estado,
  consentimento: estado === "ativo",
  consentimento_em: null,
  consentimento_revogado_em: null,
  termo_desatualizado: estado === "termo_desatualizado",
  termo_versao: null,
  conectado_texto: estado === "ativo" ? "Conectado desde 10/11/26" : null,
});

describe("conexões do atleta", () => {
  it("GET /atletas/{id}/professores devolve as conexões e a linha pronta", async () => {
    const corpo = { atleta_id: 3, termo_vigente: "termo@1", professores: [v(1, "ativo")], seu_professor: SEU };
    const f = fetchCom(200, corpo);
    const r = await buscarConexoes(3, { ...base, fetch: f });
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/atletas/3/professores");
    expect(r.ok && r.dados.seu_professor.texto).toBe("Carlos vê seus treinos e check-ins");
  });
  it("resposta sem a lista ou sem a linha pronta é erro (a tela não inventa frase)", async () => {
    expect((await buscarConexoes(3, { ...base, fetch: fetchCom(200, { professores: [] }) })).ok).toBe(false);
    expect((await buscarConexoes(3, { ...base, fetch: fetchCom(200, { seu_professor: SEU }) })).ok).toBe(false);
    expect((await buscarConexoes(3, { ...base, fetch: fetchCom(200, { professores: [], seu_professor: {} }) })).ok).toBe(false);
  });
  it("queda de rede e 500 viram erro, sem lançar", async () => {
    const f = jest.fn(async () => {
      throw new Error("x");
    }) as unknown as typeof fetch;
    const r = await buscarConexoes(3, { ...base, fetch: f });
    expect(!r.ok && r.erro.tipo).toBe("rede");
    const e = await buscarConexoes(3, { ...base, fetch: fetchCom(500, {}) });
    expect(!e.ok && e.erro.tipo).toBe("http");
  });
  it("desconectar: DELETE /atletas/{id}/conexoes/{professor_id} e 204; 404 volta como não encontrado", async () => {
    const f = fetchCom(204);
    expect((await desconectar(3, 11, { ...base, fetch: f })).ok).toBe(true);
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/atletas/3/conexoes/11");
    expect(f.mock.calls[0][1]?.method).toBe("DELETE");
    const n = await desconectar(3, 11, { ...base, fetch: fetchCom(404, { detail: "vínculo não encontrado" }) });
    expect(!n.ok && n.erro.tipo).toBe("nao_encontrado");
  });
  it("termo atual: GET /termo-de-consentimento", async () => {
    const f = fetchCom(200, { versao: "termo@1", texto: "x" });
    const r = await buscarTermoAtual({ ...base, fetch: f });
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/termo-de-consentimento");
    expect(r.ok && r.dados.versao).toBe("termo@1");
  });
  it("cartões: a linha legada revogado não é conexão", () => {
    expect(cartoes([v(1, "ativo"), v(2, "revogado"), v(3, "aguardando"), v(4, "termo_desatualizado")]).map((x) => x.professor_id)).toEqual([1, 3, 4]);
  });
});
