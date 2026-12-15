// Integração do feedback de semana e quinzena contra a API de VERDADE (#773): só roda com `API_REAL_URL` (uvicorn local com SQLite descartável e dados
// sintéticos; porta que não seja 5433, 8000, 8001 nem 8082). Sem a variável, a suíte fica pulada e o `npm test` normal não depende de servidor.
// Preparo: API_REAL_URL, API_REAL_PROFESSOR_ID, API_REAL_ATLETA_ID, API_REAL_EMAIL e API_REAL_SENHA. Não depende dos dados: o nome do aluno, o período aberto e as semanas
// com e sem treino vêm da própria API; só precisa de um aluno conectado ao professor. O que o teste escreve ele apaga (o período padrão de semana e quinzena fica sem texto).
import { request } from "node:http";

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react-native";

import { TelaFeedbackPeriodo } from "../src/componentes/TelaFeedbackPeriodo";
import { primeiroNome } from "../src/ficha/api";
import { apagarPeriodo, buscarTelaPeriodo, enviarPeriodo, pedirRascunhoPeriodo, type EscopoPeriodo } from "../src/feedbackProfessor/periodo";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(90000);

const URL_REAL = process.env.API_REAL_URL;
const PROF = Number(process.env.API_REAL_PROFESSOR_ID ?? 0);
const ALUNO = Number(process.env.API_REAL_ATLETA_ID ?? 0);
const suite = URL_REAL ? describe : describe.skip;

/** O `fetch` do jest-expo é o do React Native (XHR), que não fala com um servidor real; aqui vai um mínimo sobre `node:http`. */
const fetchNode = ((entrada: RequestInfo | URL, init?: RequestInit) =>
  new Promise<Response>((ok, falha) => {
    const u = new URL(String(entrada));
    const req = request(u, { method: init?.method ?? "GET", headers: init?.headers as Record<string, string> }, (res) => {
      const partes: Buffer[] = [];
      res.on("data", (d) => partes.push(d));
      res.on("end", () => {
        const corpo = Buffer.concat(partes).toString("utf8");
        const status = res.statusCode ?? 0;
        ok({ ok: status >= 200 && status < 300, status, json: async () => JSON.parse(corpo) } as unknown as Response);
      });
    });
    req.on("error", falha);
    if (init?.body) req.write(String(init.body));
    req.end();
  })) as typeof fetch;

suite("contra a API real (sintética, local)", () => {
  let fetchFn: typeof fetch;
  let opcoes: { baseUrl: string; fetch: typeof fetch };
  let nome: string; // primeiro nome do aluno, como a tela o usa

  beforeAll(async () => {
    const r = await fetchNode(`${URL_REAL}/sessao`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ email: process.env.API_REAL_EMAIL, senha: process.env.API_REAL_SENHA }) });
    const { token } = (await r.json()) as { token: string };
    fetchFn = ((i: RequestInfo | URL, init?: RequestInit) => fetchNode(i, { ...init, headers: { ...(init?.headers as object), Authorization: `Bearer ${token}` } })) as typeof fetch;
    opcoes = { baseUrl: URL_REAL!, fetch: fetchFn };
    for (const escopo of ["semana", "quinzena"] as const) {
      // Começa limpo: apaga o texto que um teste anterior (ou o guia) deixou no período padrão, para o contador e o botão começarem do zero.
      const t = await buscarTelaPeriodo(PROF, ALUNO, { escopo }, opcoes);
      if (!t.ok) throw new Error(`GET inicial falhou (${t.erro.tipo})`);
      nome = primeiroNome(t.dados.aluno_nome);
      await apagarPeriodo(PROF, ALUNO, { escopo, periodoInicio: t.dados.periodo_inicio }, opcoes);
    }
  });

  const props = () => ({ aoVoltar: jest.fn(), aoConcluir: jest.fn(), aoIrParaAlunos: jest.fn() });
  async function abrir(escopo: EscopoPeriodo, p = props()) {
    await render(<TelaFeedbackPeriodo apiUrl={URL_REAL!} professorId={PROF} atletaId={ALUNO} escopo={escopo} fetchFn={fetchFn} {...p} />);
    await screen.findByTestId("campo-feedback", {}, { timeout: 30000 });
    return p;
  }

  it("a semana abre no último período fechado, com o resumo da API e o limite de 1.000", async () => {
    await abrir("semana");
    expect(screen.getByTestId("texto-periodo").props.children).toMatch(/^Semana de \d\d\/\d\d a \d\d\/\d\d$/);
    expect(screen.getByText("0/1.000")).toBeTruthy();
    // O resumo vem da API: com treino, frases (até 90 caracteres cada); sem treino, "Sem treinos nesta semana.".
    const frases = screen.queryAllByTestId(/^frase-/);
    if (frases.length > 0) for (const f of frases) expect(String(f.props.accessibilityLabel).split(". Item")[0].length).toBeLessThanOrEqual(90);
    else expect(screen.getByText("Sem treinos nesta semana.")).toBeTruthy();
    expect(screen.getByText(`${nome} lê este texto no resumo da semana.`)).toBeTruthy();
    expect(screen.queryByText(/Na quinzena, a diferença da forma/)).toBeNull();
  });

  it("a quinzena abre na quinzena que termina no último domingo fechado", async () => {
    await abrir("quinzena");
    expect(screen.getByTestId("texto-periodo").props.children).toMatch(/^Quinzena de \d\d\/\d\d a \d\d\/\d\d$/);
    expect(screen.queryByTestId("linha-quinzena")).toBeNull();
  });

  it("rascunho: com provedor, o texto vai ao campo; sem provedor ou recusado, a faixa traz a mensagem da API e o campo fica intacto", async () => {
    await abrir("semana");
    const t = await buscarTelaPeriodo(PROF, ALUNO, { escopo: "semana" }, opcoes);
    const disponivel = t.ok && t.dados.rascunho_disponivel;
    if (!disponivel) {
      expect(screen.queryByTestId("usar-rascunho")).toBeNull(); // período sem treino: o botão não aparece
      return;
    }
    await fireEvent.press(screen.getByTestId("usar-rascunho"));
    await waitFor(() => expect(screen.queryByTestId("linha-rascunho") ?? screen.queryByTestId("faixa-rascunho")).toBeTruthy(), { timeout: 30000 });
    const valor = screen.getByTestId("campo-feedback").props.value as string;
    if (screen.queryByTestId("linha-rascunho")) expect(valor.trim()).not.toBe(""); // aprovado: o texto do rascunho
    else expect(valor).toBe(""); // recusado: nada foi escrito
  });

  it("enviar, reabrir com o texto, editar e apagar", async () => {
    const p = await abrir("semana");
    const periodo = screen.getByTestId("texto-periodo").props.children as string;
    await fireEvent.changeText(screen.getByTestId("campo-feedback"), "Texto sintético do professor para a semana.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(p.aoConcluir).toHaveBeenCalledWith(`Feedback enviado para ${nome}.`), { timeout: 30000 });
    await screen.unmount();

    const q = await abrir("semana");
    expect(screen.getByTestId("campo-feedback").props.value).toBe("Texto sintético do professor para a semana.");
    expect(screen.getByText("Salvar alterações")).toBeTruthy();
    expect(screen.getByTestId("enviado-em").props.children).toMatch(/^Você enviou este feedback em \d\d\/\d\d\./);
    await fireEvent.press(screen.getByTestId("botao-periodo"));
    await screen.findByText("JÁ ENVIADOS");
    const enviados = screen.getAllByText("Enviado");
    expect(enviados.length).toBeGreaterThanOrEqual(2); // nas duas seções (dentro da janela e com texto)
    expect(within(screen.getByTestId("folha-periodo")).getAllByText(periodo).length).toBeGreaterThanOrEqual(2);
    await fireEvent.press(screen.getByTestId("fechar-folha"));
    await fireEvent.changeText(screen.getByTestId("campo-feedback"), "Texto sintético revisto.");
    await fireEvent.press(screen.getByTestId("enviar"));
    await waitFor(() => expect(q.aoConcluir).toHaveBeenCalledWith(`Feedback atualizado para ${nome}.`), { timeout: 30000 });
    await screen.unmount();

    const r = await abrir("semana");
    expect(screen.getByTestId("campo-feedback").props.value).toBe("Texto sintético revisto.");
    await fireEvent.press(screen.getByTestId("apagar-feedback"));
    await fireEvent.press(await screen.findByText("Apagar"));
    await waitFor(() => expect(r.aoConcluir).toHaveBeenCalledWith("Feedback apagado."), { timeout: 30000 });
    const tela = await buscarTelaPeriodo(PROF, ALUNO, { escopo: "semana" }, opcoes);
    const outra = await apagarPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: tela.ok ? tela.dados.periodo_inicio : null }, opcoes);
    expect(outra.ok).toBe(true); // `204` também sem texto
  });

  it("erros por código: periodo_invalido, texto_vazio, texto_longo, periodo_sem_treino", async () => {
    const t = await buscarTelaPeriodo(PROF, ALUNO, { escopo: "semana" }, opcoes);
    expect(t.ok).toBe(true);
    const inicio = t.ok ? t.dados.periodo_inicio! : "";
    const codigo = (r: { ok: boolean; erro?: { tipo: string; codigo?: string } }) => (r.ok ? "ok" : `${r.erro!.tipo}:${r.erro!.codigo}`);
    expect(codigo(await enviarPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: "2020-01-06" }, "x", opcoes))).toBe("validacao:periodo_invalido");
    expect(codigo(await enviarPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: inicio }, "   ", opcoes))).toBe("validacao:texto_vazio");
    expect(codigo(await enviarPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: inicio }, "a".repeat(1001), opcoes))).toBe("validacao:texto_longo");
    expect(codigo(await buscarTelaPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: "2020-01-06" }, opcoes))).toBe("validacao:periodo_invalido");
    // Um período sem treino, procurado na própria API (o rascunho dele dá `periodo_sem_treino`); se todos têm treino, esta parte não se aplica.
    const lista = t.ok ? t.dados.periodos : [];
    let vazio: string | null = null;
    for (const p of lista) {
      const g = await buscarTelaPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: p.periodo_inicio }, opcoes);
      if (g.ok && g.dados.resumo_periodo?.frases.length === 0) {
        vazio = p.periodo_inicio;
        break;
      }
    }
    if (vazio) expect(codigo(await pedirRascunhoPeriodo(PROF, ALUNO, { escopo: "semana", periodoInicio: vazio }, opcoes))).toBe("validacao:periodo_sem_treino");
  });

  it("conexão desfeita: aluno que não é do professor responde 404 uniforme", async () => {
    const r = await buscarTelaPeriodo(PROF, 9999, { escopo: "semana" }, opcoes);
    expect(r.ok).toBe(false);
    expect(!r.ok && r.erro.tipo).toBe("desfeita");
  });
});
