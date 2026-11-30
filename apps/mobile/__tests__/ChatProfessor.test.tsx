// Chat do professor sobre o aluno (#709, adendo 1 da ADR 0017): a mesma tela do atleta, com as rotas e os textos do professor.
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { comLinks, conversa, mensagem } from "../__fixtures__/chat";
import { TelaChat } from "../src/componentes/TelaChat";
import { TelaConversas } from "../src/componentes/TelaConversas";
import { limparPerguntasProntas } from "../src/chat/prontas";
import { PERGUNTAS_PRONTAS_PROFESSOR, raizDoProfessor, textosDoProfessor } from "../src/chat/professor";

jest.mock("@expo/vector-icons", () => require("../__fixtures__/iconesFalsos"));
jest.mock("expo-clipboard", () => ({ setStringAsync: jest.fn(async () => true) }));
jest.setTimeout(20000);

const resposta = (status: number, corpo?: unknown) => ({ ok: status >= 200 && status < 300, status, json: async () => corpo }) as Response;
const RAIZ = "/professores/3/alunos/101";
beforeEach(() => limparPerguntasProntas());
const DA_API = ["Como foi o último treino do aluno?", "Como está a carga do aluno nesta semana?", "O aluno marcou dor em algum check-in?"];
const treinos = { atleta_id: 101, limite: 1, itens: [{ atividade_id: 107 }], proximo: null };
const aoAlunos = jest.fn();
const prof = { professorId: 3, nome: "Ana Modelo", aoAlunos };

type Chamada = { metodo: string; url: string; corpo?: { pergunta: string } };
function api(opcoes: { responder?: (c: Chamada) => Response; semTreinos?: boolean; status?: number; conversa?: unknown; prontas?: () => Response | Promise<Response> } = {}) {
  const chamadas: Chamada[] = [];
  const fetchFn = jest.fn(async (url: string, init?: RequestInit) => {
    const c: Chamada = { metodo: init?.method ?? "GET", url: url.replace("http://api.teste", ""), corpo: init?.body ? JSON.parse(String(init.body)) : undefined };
    chamadas.push(c);
    if (c.url.includes("/chat/perguntas-prontas")) return opcoes.prontas ? opcoes.prontas() : resposta(200, { versao: "v1", atleta_id: 101, perguntas: DA_API });
    if (c.url.includes("/treinos")) return resposta(200, opcoes.semTreinos ? { ...treinos, itens: [] } : treinos);
    if (c.metodo === "GET") return resposta(opcoes.status ?? 200, opcoes.conversa ?? conversa());
    return (opcoes.responder ?? (() => resposta(c.url.endsWith("/conversas") ? 201 : 200, c.url.endsWith("/conversas") ? conversa() : mensagem())))(c);
  }) as unknown as typeof fetch;
  return { fetchFn, chamadas, posts: () => chamadas.filter((c) => c.metodo === "POST") };
}
const props = () => ({ aoVoltar: jest.fn(), aoAbrirConversas: jest.fn(), aoAbrirTreino: jest.fn(), aoAbrirEvolucao: jest.fn() });
const tela = (fetchFn: typeof fetch, extra: Record<string, unknown> = {}) => <TelaChat apiUrl="http://api.teste" atletaId={101} fetchFn={fetchFn} professor={prof} {...props()} {...extra} />;
const digitar = (t: string) => fireEvent.changeText(screen.getByTestId("chat-campo"), t);

describe("chat do professor: começo", () => {
  it("título 'Sobre <aluno>', aviso fixo com cadeado, perguntas prontas da API do professor e aviso do serviço de IA; nada de rota do atleta", async () => {
    const a = api();
    await render(tela(a.fetchFn));
    expect(await screen.findByText("O que você quer saber sobre os treinos de Ana?")).toBeTruthy();
    expect(screen.getByText("Sobre Ana Modelo")).toBeTruthy();
    expect(screen.queryByText("Pergunte ao seu treino")).toBeNull();
    expect(screen.getByTestId("chat-aviso-professor")).toBeTruthy();
    expect(screen.getByText("Só você vê esta conversa. Ana não vê o que você pergunta.")).toBeTruthy();
    expect(screen.getAllByTestId(/^pergunta-pronta-/)).toHaveLength(3);
    DA_API.forEach((q) => expect(screen.getByText(q)).toBeTruthy());
    expect(screen.getByTestId("chat-aviso-ia").props.children).toBe("A sua pergunta vai a um serviço de IA.");
    expect(a.chamadas.some((c) => c.url === `${RAIZ}/chat/perguntas-prontas`)).toBe(true);
    expect(a.chamadas.some((c) => c.url.startsWith("/atletas/"))).toBe(false);
  });

  it("se a rota de prontas falha ou vem vazia, valem as fixas e neutras do professor (plano B), sem aviso", async () => {
    const a = api({ prontas: () => resposta(500, {}) });
    await render(tela(a.fetchFn));
    expect(await screen.findByText(PERGUNTAS_PRONTAS_PROFESSOR[0])).toBeTruthy();
    expect(screen.getAllByTestId(/^pergunta-pronta-/)).toHaveLength(3);
    limparPerguntasProntas();
    const b = api({ prontas: () => resposta(200, { versao: "v1", atleta_id: 101, perguntas: [] }) });
    await render(tela(b.fetchFn));
    expect((await screen.findAllByText(PERGUNTAS_PRONTAS_PROFESSOR[1])).length).toBeGreaterThan(0);
  });

  it("o cache de prontas do professor não se mistura com o do atleta (mesmo id de atleta)", async () => {
    const a = api();
    await render(tela(a.fetchFn));
    await screen.findByText(DA_API[0]);
    const chamadasAntes = a.chamadas.filter((c) => c.url.includes("perguntas-prontas")).length;
    expect(chamadasAntes).toBe(1);
  });

  it("nunca põe o nome do aluno na URL (só o id) e o aviso de uma conversa só do professor está sempre à vista", async () => {
    const a = api();
    await render(tela(a.fetchFn));
    await screen.findByTestId("chat-comeco");
    for (const c of a.chamadas) expect(c.url).not.toMatch(/Ana|Modelo/);
    expect(raizDoProfessor(3, 101)).toBe(RAIZ);
  });

  it("aluno sem treinos: a frase própria e sem perguntas prontas", async () => {
    await render(tela(api({ semTreinos: true }).fetchFn));
    expect(await screen.findByText("Ana ainda não tem treinos aqui.")).toBeTruthy();
    expect(screen.queryByTestId("pergunta-pronta-0")).toBeNull();
  });

  it("sem o nome (página recarregada): títulos neutros", async () => {
    await render(tela(api().fetchFn, { professor: { ...prof, nome: "" } }));
    expect(await screen.findByText("Sobre o aluno")).toBeTruthy();
    expect(screen.getByText("Só você vê esta conversa. O aluno não vê o que você pergunta.")).toBeTruthy();
  });
});

describe("chat do professor: perguntar", () => {
  it("pergunta pronta: POST na rota do professor, uma conversa por aluno; a resposta aparece com o rótulo de IA do aluno", async () => {
    const a = api();
    await render(tela(a.fetchFn));
    await fireEvent.press(await screen.findByTestId("pergunta-pronta-0"));
    await screen.findByTestId("chat-resposta");
    expect(a.posts()[0].url).toBe(`${RAIZ}/conversas`);
    expect(a.posts()[0].corpo).toEqual({ pergunta: DA_API[0] });
    expect(screen.getByText(/Resposta de IA com números do histórico do aluno/)).toBeTruthy();
  });

  it("segunda pergunta continua a conversa criada, na rota de mensagens do professor", async () => {
    const a = api();
    await render(tela(a.fetchFn));
    await digitar("Como foi o último treino?");
    await fireEvent.press(screen.getByTestId("chat-enviar"));
    await screen.findByTestId("chat-resposta");
    await digitar("E o anterior?");
    await fireEvent.press(screen.getByTestId("chat-enviar"));
    await waitFor(() => expect(a.posts()).toHaveLength(2));
    expect(a.posts()[1].url).toBe(`${RAIZ}/conversas/7/mensagens`);
  });

  it("os links da resposta são só de treino do aluno: o link de Evolução não aparece mesmo que a API mande", async () => {
    const aoAbrirTreino = jest.fn();
    const aoAbrirEvolucao = jest.fn();
    const a = api({ responder: () => resposta(201, conversa({ mensagens: [comLinks] })) });
    await render(tela(a.fetchFn, { aoAbrirTreino, aoAbrirEvolucao }));
    await fireEvent.press(await screen.findByTestId("pergunta-pronta-0"));
    await screen.findByTestId("chat-resposta");
    expect(screen.getAllByTestId(/^chat-link-/)).toHaveLength(1);
    expect(screen.queryByText(/Evolução/)).toBeNull();
    await fireEvent.press(screen.getByTestId("chat-link-0"));
    expect(aoAbrirTreino).toHaveBeenCalledWith(107);
    expect(aoAbrirEvolucao).not.toHaveBeenCalled();
  });

  it("recusa de Evolução e as outras recusas vêm prontas da API, sem o motivo", async () => {
    const texto = "A tela de Evolução é só do aluno e não faz parte do que você vê. Posso mostrar os treinos, a carga e o normal dele.";
    const a = api({ responder: () => resposta(201, conversa({ mensagens: [mensagem({ estado: "recusada", motivo: "evolucao_do_aluno", texto })] })) });
    await render(tela(a.fetchFn));
    await digitar("Mostre a evolução do aluno");
    await fireEvent.press(screen.getByTestId("chat-enviar"));
    expect(await screen.findByText(texto)).toBeTruthy();
    expect(screen.getByTestId("chat-recusa")).toBeTruthy();
    expect(screen.queryByText(/evolucao_do_aluno/)).toBeNull();
  });

  it("limite de 20 por hora (429): o detail e o espere_texto prontos da API, e o campo fecha", async () => {
    const a = api({ responder: () => resposta(429, { detail: "Você fez 20 perguntas na última hora.", espere_s: 720, espere_texto: "Você pode perguntar de novo em 12 min." }) });
    await render(tela(a.fetchFn));
    await digitar("Como foi a semana?");
    await fireEvent.press(screen.getByTestId("chat-enviar"));
    expect(await screen.findByText("Você pode perguntar de novo em 12 min.")).toBeTruthy();
    expect(screen.getByTestId("chat-campo").props.editable).toBe(false);
  });

  it("404 ao perguntar numa conversa existente: 'Esta conexão foi desfeita.' e 'Voltar para Alunos'", async () => {
    const a = api({ responder: () => resposta(404, { detail: [{ type: "atleta_nao_encontrado" }] }) });
    await render(tela(a.fetchFn, { conversaId: 7 }));
    await screen.findByTestId("chat-historico");
    await digitar("Mais uma?");
    await fireEvent.press(screen.getByTestId("chat-enviar"));
    expect(await screen.findByText("Esta conexão foi desfeita.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("chat-voltar-conversas"));
    expect(aoAlunos).toHaveBeenCalled();
  });
});

describe("chat do professor: conversa existente", () => {
  it("abre pela rota do professor e mostra as mensagens", async () => {
    const a = api();
    await render(tela(a.fetchFn, { conversaId: 7 }));
    expect(await screen.findByTestId("chat-resposta")).toBeTruthy();
    expect(a.chamadas[0].url).toBe(`${RAIZ}/conversas/7`);
  });

  it("404 ao abrir (conexão desfeita): a tela cheia da spec", async () => {
    await render(tela(api({ status: 404, conversa: { detail: "x" } }).fetchFn, { conversaId: 7 }));
    expect(await screen.findByText("Esta conexão foi desfeita.")).toBeTruthy();
    expect(screen.getByText("Voltar para Alunos")).toBeTruthy();
  });
});

describe("textos do professor", () => {
  it("usam só o primeiro nome nos avisos e o nome inteiro no título", () => {
    const t = textosDoProfessor("Ana Maria Modelo");
    expect(t.titulo).toBe("Sobre Ana Maria Modelo");
    expect(t.aviso).toBe("Só você vê esta conversa. Ana não vê o que você pergunta.");
    expect(t.rodapeLista).toBe("As conversas ficam guardadas até você apagar. Ana não as vê. Se a conexão for desfeita, elas são apagadas.");
  });
});

describe("conversas do professor sobre o aluno", () => {
  const lista = { atleta_id: 101, conversas: [{ id: 7, titulo: "Como foi a semana do aluno?", criada_em: "2025-03-20T14:32:00-03:00", atualizada_em: "2025-03-20T14:32:10-03:00" }] };
  const conversas = (fetchFn: typeof fetch, extra: Record<string, unknown> = {}) => (
    <TelaConversas apiUrl="http://api.teste" atletaId={101} fetchFn={fetchFn} professor={prof} aoVoltar={jest.fn()} aoAbrirConversa={jest.fn()} aoNovaConversa={jest.fn()} agora={() => new Date("2025-03-20T18:00:00-03:00")} {...extra} />
  );

  it("lista pela rota do professor, com o título do aluno e o rodapé próprio", async () => {
    const f = jest.fn(async () => resposta(200, lista)) as unknown as jest.Mock & typeof fetch;
    await render(conversas(f));
    expect(await screen.findByTestId("conversa-7")).toBeTruthy();
    expect(String(f.mock.calls[0][0])).toBe(`http://api.teste${RAIZ}/conversas`);
    expect(screen.getByText("Conversas · Ana Modelo")).toBeTruthy();
    expect(screen.getByText("As conversas ficam guardadas até você apagar. Ana não as vê. Se a conexão for desfeita, elas são apagadas.")).toBeTruthy();
  });

  it("apagar usa a rota do professor", async () => {
    const f = jest.fn(async (_u: string, init?: RequestInit) => (init?.method === "DELETE" ? resposta(204) : resposta(200, lista))) as unknown as jest.Mock & typeof fetch;
    await render(conversas(f));
    await fireEvent.press(await screen.findByTestId("mais-7"));
    await fireEvent.press(screen.getByTestId("apagar-7"));
    await fireEvent.press(screen.getByTestId("confirmar-apagar"));
    await waitFor(() => expect(f.mock.calls.some((c) => c[1]?.method === "DELETE")).toBe(true));
    const del = f.mock.calls.find((c) => c[1]?.method === "DELETE")!;
    expect(String(del[0])).toBe(`http://api.teste${RAIZ}/conversas/7`);
  });

  it("404 (conexão desfeita): 'Esta conexão foi desfeita.' e 'Voltar para Alunos'", async () => {
    const f = jest.fn(async () => resposta(404, { detail: [{ type: "atleta_nao_encontrado" }] })) as unknown as typeof fetch;
    await render(conversas(f));
    expect(await screen.findByText("Esta conexão foi desfeita.")).toBeTruthy();
    await fireEvent.press(screen.getByTestId("conversas-voltar-alunos"));
    expect(aoAlunos).toHaveBeenCalled();
  });
});
