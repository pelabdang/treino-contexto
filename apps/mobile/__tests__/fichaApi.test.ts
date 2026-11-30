import { buscarResumo, buscarSemanaDoAluno, buscarTreinoDoAluno, buscarTreinosDoAluno, conexaoDesfeita, conexaoDesfeitaNoTreino, primeiroNome } from "../src/ficha/api";

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const fetchCom = (status: number, corpo?: unknown) => jest.fn(async (..._a: Parameters<typeof fetch>) => resposta(status, corpo)) as jest.Mock & typeof fetch;
const base = { baseUrl: "http://api.teste" };

describe("rotas de leitura da ficha (sob /professores/{id}/alunos/{atleta_id})", () => {
  it("resumo, treinos, treino e semana: GET nos caminhos do professor, nenhum em /atletas", async () => {
    const f = fetchCom(200, {});
    await buscarResumo(3, 101, { ...base, fetch: f });
    await buscarTreinosDoAluno(3, 101, { limite: 10, modalidade: "corrida", antesDe: "c2" }, { ...base, fetch: f });
    await buscarTreinoDoAluno(3, 101, 21, { ...base, fetch: f });
    await buscarSemanaDoAluno(3, 101, { ...base, fetch: f });
    expect(f.mock.calls.map((c) => String(c[0]))).toEqual([
      "http://api.teste/professores/3/alunos/101/resumo",
      "http://api.teste/professores/3/alunos/101/treinos?limite=10&antes_de=c2&modalidade=corrida",
      "http://api.teste/professores/3/alunos/101/treinos/21",
      "http://api.teste/professores/3/alunos/101/semana-padrao",
    ]);
    for (const c of f.mock.calls) expect(String(c[0])).not.toMatch(/\/atletas\//);
  });
  it("404 de aluno é conexão desfeita; no treino, só com atleta_nao_encontrado", async () => {
    const r = await buscarResumo(3, 101, { ...base, fetch: fetchCom(404, { detail: [{ type: "atleta_nao_encontrado" }] }) });
    expect(!r.ok && conexaoDesfeita(r.erro)).toBe(true);
    const t = await buscarTreinoDoAluno(3, 101, 21, { ...base, fetch: fetchCom(404, { detail: [{ type: "atleta_nao_encontrado" }] }) });
    expect(!t.ok && conexaoDesfeitaNoTreino(t.erro)).toBe(true);
    const o = await buscarTreinoDoAluno(3, 101, 21, { ...base, fetch: fetchCom(404, { detail: "atividade não encontrada" }) });
    expect(!o.ok && conexaoDesfeitaNoTreino(o.erro)).toBe(false);
  });
  it("primeiro nome", () => {
    expect(primeiroNome("Ana Maria Modelo")).toBe("Ana");
  });
});
