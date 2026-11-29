import { cancelarConvite, desfazerConexao, iniciais, listarAlunos, listarConvitesAbertos, porNome, validadeCurta } from "../src/alunos/api";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const fetchCom = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;
const base = { baseUrl: "http://api.teste" };

describe("chamadas do professor", () => {
  it("convites abertos: GET com ?estado=aberto, lista simples", async () => {
    const f = fetchCom(200, [{ convite_id: 1, estado: "aberto", criado_em: "x", expira_em: "y", etiqueta: "Ana" }]);
    const r = await listarConvitesAbertos(7, { ...base, fetch: f });
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/7/convites?estado=aberto");
    expect(r.ok && r.dados[0].etiqueta).toBe("Ana");
  });
  it("cancelar convite: DELETE e 204", async () => {
    const f = fetchCom(204);
    const r = await cancelarConvite(7, 12, { ...base, fetch: f });
    expect(r.ok).toBe(true);
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/7/convites/12");
    expect(f.mock.calls[0][1]?.method).toBe("DELETE");
  });
  it("cancelar convite: 404 e 409 voltam como erro que a tela reconhece", async () => {
    const n = await cancelarConvite(7, 12, { ...base, fetch: fetchCom(404, { detail: [{ type: "convite_inexistente" }] }) });
    expect(!n.ok && n.erro.tipo).toBe("nao_encontrado");
    const c = await cancelarConvite(7, 12, { ...base, fetch: fetchCom(409, { detail: [{ type: "convite_nao_aberto" }] }) });
    expect(!c.ok && c.erro.tipo === "http" && c.erro.status).toBe(409);
  });
  it("alunos: aceita a lista direta ou { alunos }", async () => {
    const a = [{ atleta_id: 1, nome: "Ana Modelo" }];
    const f = fetchCom(200, a);
    const r = await listarAlunos(7, { ...base, fetch: f });
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/7/alunos");
    expect(r.ok && r.dados).toEqual(a);
    const e = await listarAlunos(7, { ...base, fetch: fetchCom(200, { alunos: a }) });
    expect(e.ok && e.dados).toEqual(a);
    const ruim = await listarAlunos(7, { ...base, fetch: fetchCom(200, { outra: 1 }) });
    expect(ruim.ok).toBe(false);
  });
  it("desfazer: DELETE no aluno e 204", async () => {
    const f = fetchCom(204);
    expect((await desfazerConexao(7, 101, { ...base, fetch: f })).ok).toBe(true);
    expect(String(f.mock.calls[0][0])).toBe("http://api.teste/professores/7/alunos/101");
    expect(f.mock.calls[0][1]?.method).toBe("DELETE");
  });
  it("queda de rede vira erro de rede, sem lançar", async () => {
    const f = jest.fn(async () => {
      throw new Error("x");
    }) as unknown as typeof fetch;
    const r = await listarAlunos(7, { ...base, fetch: f });
    expect(!r.ok && r.erro.tipo).toBe("rede");
  });
});

describe("apresentação", () => {
  it("ordem alfabética em pt-BR", () => {
    expect(porNome([{ atleta_id: 1, nome: "Zélia" }, { atleta_id: 2, nome: "Ana" }, { atleta_id: 3, nome: "Álvaro" }]).map((a) => a.nome)).toEqual(["Álvaro", "Ana", "Zélia"]);
  });
  it("iniciais: primeira e última palavra", () => {
    expect(iniciais("Ana Modelo")).toBe("AM");
    expect(iniciais("Bruno")).toBe("B");
    expect(iniciais("ana maria de souza")).toBe("AS");
    expect(iniciais("  ")).toBe("?");
  });
  it("validade: dd/mm, hh:mm; data ruim vira vazio", () => {
    expect(validadeCurta("2099-12-01T14:20:00")).toBe("01/12, 14:20");
    expect(validadeCurta("lixo")).toBe("");
  });
});
