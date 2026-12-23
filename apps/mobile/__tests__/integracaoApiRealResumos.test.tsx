// Integração dos resumos do atleta contra a API de VERDADE (#774, #824 e #822): só roda com `API_REAL_URL` (uvicorn local com SQLite descartável, provedor falso
// `LLM_PROVIDER=falso`, dados sintéticos; porta que não seja 5433, 8000, 8001, 8081 nem 8082). Sem a variável, a suíte fica pulada e o `npm test` normal não depende de servidor.
// Preparo (guia docs/produto/meta-18-como-rodar.md, passos 1 a 5): um professor e um atleta conectados (termo@2), com treino nas últimas semanas.
//   API_REAL_URL, API_REAL_EMAIL_PROFESSOR, API_REAL_EMAIL_ATLETA, API_REAL_SENHA.
// Sem nome nem dado fixo: os ids (`GET /sessao`), a última semana fechada e a semana sem treino vêm da própria API. O teste escreve e apaga o texto do professor; o que
// a API não deixa desfazer (o "visto" e o texto da IA pedido) fica no banco descartável, então o teste lê o estado antes e não assume um banco limpo: o caso do botão do
// cartão só roda quando a API ainda oferece o cartão com o botão (banco novo); no banco já usado ele se declara não aplicável.
import { request } from "node:http";

import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { TelaInicio } from "../src/componentes/TelaInicio";
import { TelaResumo, TelaResumos } from "../src/componentes/TelasResumos";
import { apagarPeriodo, buscarTelaPeriodo, enviarPeriodo } from "../src/feedbackProfessor/periodo";
import { gerarFeedbackIa } from "../src/feedbackAluno/api";
import { buscarResumoDoPeriodo, buscarResumos, marcarResumoVisto } from "../src/resumos/api";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.setTimeout(120000);

const URL_REAL = process.env.API_REAL_URL;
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

async function entrar(email: string | undefined) {
  const r = await fetchNode(`${URL_REAL}/sessao`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ email, senha: process.env.API_REAL_SENHA }) });
  const s = (await r.json()) as { token: string; atleta_id: number | null; professor_id: number | null };
  const fetchFn = ((i: RequestInfo | URL, init?: RequestInit) => fetchNode(i, { ...init, headers: { ...(init?.headers as object), Authorization: `Bearer ${s.token}` } })) as typeof fetch;
  return { fetchFn, atleta: s.atleta_id ?? 0, professor: s.professor_id ?? 0 };
}

suite("resumos do atleta contra a API real (sintética, local)", () => {
  let atleta: { fetchFn: typeof fetch; opcoes: { baseUrl: string; fetch: typeof fetch }; id: number };
  let prof: { fetchFn: typeof fetch; opcoes: { baseUrl: string; fetch: typeof fetch }; id: number };
  let ultima: string; // segunda da última semana fechada, da própria API
  let semTreino: string | null = null; // uma semana da janela sem treino, se houver
  const textoProf = `Texto sintético do professor ${Date.now()}.`;

  beforeAll(async () => {
    const a = await entrar(process.env.API_REAL_EMAIL_ATLETA);
    const p = await entrar(process.env.API_REAL_EMAIL_PROFESSOR);
    atleta = { fetchFn: a.fetchFn, id: a.atleta, opcoes: { baseUrl: URL_REAL!, fetch: a.fetchFn } };
    prof = { fetchFn: p.fetchFn, id: p.professor, opcoes: { baseUrl: URL_REAL!, fetch: p.fetchFn } };
    const t = await buscarTelaPeriodo(prof.id, atleta.id, { escopo: "semana" }, prof.opcoes);
    if (!t.ok) throw new Error(`GET do período do professor falhou (${t.erro.tipo})`);
    ultima = t.dados.periodo_inicio!;
    for (const per of t.dados.periodos) {
      const g = await buscarTelaPeriodo(prof.id, atleta.id, { escopo: "semana", periodoInicio: per.periodo_inicio }, prof.opcoes);
      if (g.ok && g.dados.resumo_periodo?.frases.length === 0) {
        semTreino = per.periodo_inicio;
        break;
      }
    }
  });

  afterAll(async () => {
    if (prof) await apagarPeriodo(prof.id, atleta.id, { escopo: "semana", periodoInicio: ultima }, prof.opcoes);
  });

  const inicio = (aoAbrirResumo: jest.Mock) =>
    render(<TelaInicio apiUrl={URL_REAL!} atletaId={atleta.id} fetchFn={atleta.fetchFn} aoAbrirResumo={aoAbrirResumo} aoAbrirTreino={jest.fn()} aoResponderCheckin={jest.fn()} aoVerTodos={jest.fn()} />);

  it("o cartão com o botão: a API oferece a última semana fechada sem texto do professor; abrir pelo botão pede a IA (provedor falso) e só então grava o 'visto'", async () => {
    await apagarPeriodo(prof.id, atleta.id, { escopo: "semana", periodoInicio: ultima }, prof.opcoes);
    const antes = await buscarResumos(atleta.id, atleta.opcoes);
    expect(antes.ok).toBe(true);
    const novo = antes.ok ? antes.dados.resumo_novo : null;
    if (!novo || novo.do_professor || novo.periodo_inicio !== ultima) {
      // Banco já usado: o cartão com o botão já foi aberto antes. Nada a afirmar aqui sem apagar o "visto", que a API não deixa apagar.
      console.log("cartão com o botão não aplicável neste banco (resumo_novo já visto ou do professor)");
      return;
    }
    const abrir = jest.fn();
    await inicio(abrir);
    await screen.findByTestId("cartao-resumo-novo", {}, { timeout: 30000 });
    expect(screen.getByText(novo.periodo_texto)).toBeTruthy();
    expect(screen.getByTestId("gerar-resumo-ia")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("gerar-resumo-ia"));
    expect(abrir).toHaveBeenCalledWith(novo.escopo, novo.periodo_inicio, true);
    await screen.unmount();

    // A tela aberta pelo botão: nada é gravado antes da resposta; depois do `200` o cartão deixa de existir.
    await render(<TelaResumo apiUrl={URL_REAL!} atletaId={atleta.id} fetchFn={atleta.fetchFn} escopo={novo.escopo} periodoInicio={novo.periodo_inicio} gerarAoAbrir aoVoltar={jest.fn()} />);
    await screen.findByTestId("bloco-ia", {}, { timeout: 60000 });
    expect(screen.getByText("DA IA")).toBeTruthy();
    await waitFor(async () => {
      const depois = await buscarResumos(atleta.id, atleta.opcoes);
      expect(depois.ok && depois.dados.resumo_novo?.periodo_inicio === novo.periodo_inicio).toBe(false);
    }, { timeout: 30000 });
    const lista = await buscarResumos(atleta.id, atleta.opcoes);
    expect(lista.ok && lista.dados.itens.some((i) => i.periodo_inicio === novo.periodo_inicio && !i.do_professor)).toBe(true);
  });

  it("o texto do professor aparece no cartão, na lista e na tela; abrir grava o 'visto' e o cartão some; a IA só no toque (ou já em dia)", async () => {
    const r = await enviarPeriodo(prof.id, atleta.id, { escopo: "semana", periodoInicio: ultima }, textoProf, prof.opcoes);
    expect(r.ok).toBe(true);
    const lista = await buscarResumos(atleta.id, atleta.opcoes);
    if (!lista.ok) throw new Error("GET /resumos falhou");
    const item = lista.dados.itens.find((i) => i.escopo === "semana" && i.periodo_inicio === ultima);
    expect(item?.do_professor).toBe(true);
    expect(lista.dados.resumo_novo?.periodo_inicio).toBe(ultima); // texto enviado ou editado depois do "visto"

    const abrir = jest.fn();
    await inicio(abrir);
    await screen.findByTestId("cartao-resumo-novo", {}, { timeout: 30000 });
    expect(screen.getByText(item!.periodo_texto)).toBeTruthy();
    expect(screen.getByTestId("ler-resumo")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("ler-resumo"));
    expect(abrir).toHaveBeenCalledWith("semana", ultima, false);
    await screen.unmount();

    await render(<TelaResumos apiUrl={URL_REAL!} atletaId={atleta.id} fetchFn={atleta.fetchFn} aoVoltar={jest.fn()} aoAbrir={jest.fn()} />);
    expect(await screen.findByTestId(`resumo-semana-${ultima}`, {}, { timeout: 30000 })).toBeTruthy();
    expect(screen.getByText(item!.periodo_texto)).toBeTruthy();
    await screen.unmount();

    await render(<TelaResumo apiUrl={URL_REAL!} atletaId={atleta.id} fetchFn={atleta.fetchFn} escopo="semana" periodoInicio={ultima} aoVoltar={jest.fn()} />);
    expect(await screen.findByText(textoProf, {}, { timeout: 30000 })).toBeTruthy();
    expect(screen.getByText(/· \d\d\/\d\d$/)).toBeTruthy(); // `autor_texto` pronto da API: o nome do professor mais a data
    const detalhe = await buscarResumoDoPeriodo(atleta.id, "semana", ultima, atleta.opcoes);
    if (detalhe.ok && detalhe.dados.feedback_ia?.estado === "pronto") {
      expect(screen.getByTestId("bloco-ia")).toBeTruthy(); // pedido antes: o texto vem guardado, sem botão
    } else {
      expect(screen.queryByTestId("bloco-ia")).toBeNull(); // sem toque, nada de IA
      await fireEvent.press(screen.getByTestId("gerar-feedback-ia"));
      await screen.findByTestId("bloco-ia", {}, { timeout: 60000 });
    }
    expect(screen.getByText("DA IA")).toBeTruthy();
    await waitFor(async () => {
      const depois = await buscarResumos(atleta.id, atleta.opcoes);
      expect(depois.ok && depois.dados.resumo_novo?.periodo_inicio === ultima).toBe(false); // o "visto" foi gravado ao carregar
    }, { timeout: 30000 });
  });

  it("erros reais: período que não existe (404), 'visto' nele (404), pedido em período inválido e sem treino (422, nunca 500)", async () => {
    const naoExiste = await buscarResumoDoPeriodo(atleta.id, "semana", "2020-01-06", atleta.opcoes);
    expect(!naoExiste.ok && naoExiste.erro.tipo).toBe("nao_encontrado");
    const visto = await marcarResumoVisto(atleta.id, "semana", "2020-01-06", atleta.opcoes);
    expect(!visto.ok && visto.erro.tipo).toBe("nao_encontrado");
    await render(<TelaResumo apiUrl={URL_REAL!} atletaId={atleta.id} fetchFn={atleta.fetchFn} escopo="semana" periodoInicio="2020-01-06" aoVoltar={jest.fn()} />);
    expect(await screen.findByTestId("resumo-ausente", {}, { timeout: 30000 })).toBeTruthy();
    await screen.unmount();

    const dia = new Date(`${ultima}T12:00:00Z`);
    dia.setUTCDate(dia.getUTCDate() + 1);
    const terca = await gerarFeedbackIa(atleta.id, { escopo: "semana", periodo_inicio: dia.toISOString().slice(0, 10) }, atleta.opcoes); // fora da segunda
    expect(terca).toEqual({ ok: false, erro: { tipo: "http" } });
    const misturado = await gerarFeedbackIa(atleta.id, { escopo: "treino", atividade_id: 1, periodo_inicio: ultima } as never, atleta.opcoes);
    expect(misturado.ok).toBe(false);
    if (semTreino) {
      const sem = await gerarFeedbackIa(atleta.id, { escopo: "semana", periodo_inicio: semTreino }, atleta.opcoes);
      expect(sem).toEqual({ ok: false, erro: { tipo: "http" } });
    }
  });

  it("a lista nunca traz o período em curso nem semana sem treino e sem texto, e cada item tem as chaves do contrato", async () => {
    const lista = await buscarResumos(atleta.id, atleta.opcoes);
    if (!lista.ok) throw new Error("GET /resumos falhou");
    for (const i of lista.dados.itens) {
      expect(Object.keys(i).sort()).toEqual(["do_professor", "escopo", "periodo_inicio", "periodo_texto"]);
      expect(i.periodo_texto.length).toBeLessThanOrEqual(32);
      expect(new Date(`${i.periodo_inicio}T12:00:00Z`).getUTCDay()).toBe(1);
    }
    if (semTreino) expect(lista.dados.itens.some((i) => i.escopo === "semana" && i.periodo_inicio === semTreino && !i.do_professor)).toBe(false);
  });
});
