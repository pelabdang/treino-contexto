// Feedback escrito pelo professor (#758, ADR 0019). A API real é a do PR #771 (services/api/app/rotas/feedback_professor.py): `GET`, `PUT`, `DELETE`
// e `POST .../rascunho` em `/professores/{id}/alunos/{atleta_id}/feedbacks`. Treino fica aqui; semana e quinzena (#773) ficam em `periodo.ts`, que reaproveita `pedir` e `baseFeedbacks`.
// Os tipos vivem aqui até o cliente gerado os trazer.
// Privacidade: o texto do professor, o rascunho e o texto da IA NUNCA vão para log, console, endereço, armazenamento nem mensagem de erro.
import type { OpcoesCliente } from "@treino/api-client";

/** O alvo do feedback: um treino (a API só aceita este escopo hoje). */
export type AlvoFeedback = { escopo: "treino"; atividadeId: number };

/** `FeedbackProfessorOut`. `enviado_texto`, `editado_texto` e `autor_texto` são frases prontas; `enviado_em` (UTC) o app não formata nem ordena. */
export type FeedbackDoProfessor = {
  texto: string;
  origem_texto?: string | null;
  autor_texto?: string | null;
  enviado_texto?: string | null;
  editado_texto?: string | null;
  enviado_em?: string | null;
};
/** `FeedbackIaOut`. Sem a marca (`origem_texto`) o texto não é mostrado (ADR 0019, item 7); `mensagem` e `motivo` só em `indisponivel` (o app não mostra o motivo). */
export type FeedbackDaIA = {
  estado?: "nao_pedido" | "pronto" | "desatualizado" | "indisponivel";
  texto?: string | null;
  origem_texto?: string | null;
  rodape_texto?: string | null;
  mensagem?: string | null;
  motivo?: string | null;
};

export type DadosTelaFeedback = {
  aluno_nome?: string | null;
  /** "Corrida · ter, 25/11". */
  alvo_texto?: string | null;
  aviso_nomes?: string | null;
  limite_caracteres?: number | null;
  rascunho_disponivel?: boolean | null;
  sem_exemplos_texto?: string | null;
  /** Na API real é uma lista com 0 ou 1 item (o do professor da sessão); o objeto único só vem de dados antigos. */
  feedback_professor?: FeedbackDoProfessor[] | FeedbackDoProfessor | null;
  feedback_ia?: FeedbackDaIA | null;
};

/** O feedback do professor da sessão: o primeiro item da lista (a API só manda o dele), ou o objeto. */
export const feedbackDoProfessor = (f: DadosTelaFeedback["feedback_professor"]): FeedbackDoProfessor | null => (Array.isArray(f) ? (f[0] ?? null) : (f ?? null));

/** `RascunhoOut`: `mensagem` e `motivo` só sem texto (o app não mostra o motivo). */
export type Rascunho = { texto?: string | null; mensagem?: string | null; motivo?: string | null; sem_exemplos_texto?: string | null };

export type FalhaFeedback =
  | { tipo: "rede" }
  | { tipo: "desfeita" }
  | { tipo: "nao_encontrado" }
  | { tipo: "limite_uso"; espere?: string }
  /** `codigo` é o `type` do `422` (`texto_longo`, `texto_vazio`, `periodo_invalido`, `periodo_sem_treino`...); o app nunca lê o texto do erro. */
  | { tipo: "validacao"; codigo?: string }
  | { tipo: "servidor" };
export type RetornoFeedback<T> = { ok: true; dados: T } | { ok: false; erro: FalhaFeedback };

/** Tetos da ADR 0019, item 5: reserva para quando a API não manda `limite_caracteres`. */
export const LIMITE_ADR = { treino: 700, periodo: 1000 };

/** Conta como o servidor (caracteres, não unidades UTF-16). */
export const contarCaracteres = (texto: string): number => Array.from(texto).length;

export const baseFeedbacks = (professorId: number, atletaId: number) =>
  `/professores/${encodeURIComponent(String(professorId))}/alunos/${encodeURIComponent(String(atletaId))}/feedbacks`;

const alvoDe = (alvo: AlvoFeedback): Record<string, string | number> => ({ escopo: alvo.escopo, atividade_id: alvo.atividadeId });

const consulta = (alvo: AlvoFeedback) => new URLSearchParams(Object.entries(alvoDe(alvo)).map(([k, v]) => [k, String(v)])).toString();

/** Chamada comum às rotas de feedback (treino e período). */
export async function pedir<T>(caminho: string, metodo: string, corpo: unknown, opcoes: OpcoesCliente): Promise<RetornoFeedback<T>> {
  const raiz = (opcoes.baseUrl ?? "http://localhost:8000").replace(/\/+$/, "");
  const headers: Record<string, string> = { Accept: "application/json" };
  if (corpo !== undefined) headers["Content-Type"] = "application/json";
  let r: Response;
  try {
    r = await (opcoes.fetch ?? fetch)(`${raiz}${caminho}`, { method: metodo, headers, body: corpo === undefined ? undefined : JSON.stringify(corpo) });
  } catch {
    return { ok: false, erro: { tipo: "rede" } };
  }
  if (r.status === 204) return { ok: true, dados: null as T };
  let json: unknown = null;
  try {
    json = await r.json();
  } catch {
    // corpo vazio ou que não é JSON
  }
  if (r.ok) return json === null ? { ok: false, erro: { tipo: "servidor" } } : { ok: true, dados: json as T };
  return { ok: false, erro: classificar(r.status, json) };
}

function classificar(status: number, corpo: unknown): FalhaFeedback {
  const c = (corpo && typeof corpo === "object" ? corpo : {}) as { detail?: unknown; espere_texto?: unknown };
  // O 404 uniforme da ADR 0018 é o do aluno; outro 404 (treino que não existe, rota que a API ainda não tem) não é conexão desfeita.
  if (status === 404) return JSON.stringify(c.detail ?? "").includes("atleta_nao_encontrado") ? { tipo: "desfeita" } : { tipo: "nao_encontrado" };
  if (status === 429) return { tipo: "limite_uso", espere: typeof c.espere_texto === "string" && c.espere_texto.trim() ? c.espere_texto : undefined };
  if (status === 422) {
    const itens = Array.isArray(c.detail) ? (c.detail as { type?: unknown }[]) : [];
    const codigo = itens.map((i) => i?.type).find((t): t is string => typeof t === "string");
    return { tipo: "validacao", codigo };
  }
  return { tipo: "servidor" };
}

/** `GET .../feedbacks?escopo=...`: tudo o que a tela de escrever mostra. */
export const buscarTelaFeedback = (professorId: number, atletaId: number, alvo: AlvoFeedback, opcoes: OpcoesCliente = {}) =>
  pedir<DadosTelaFeedback>(`${baseFeedbacks(professorId, atletaId)}?${consulta(alvo)}`, "GET", undefined, opcoes);

/** `PUT .../feedbacks`: envia ou substitui. O texto vai só no corpo. */
export const enviarFeedback = (professorId: number, atletaId: number, alvo: AlvoFeedback, texto: string, opcoes: OpcoesCliente = {}) =>
  pedir<unknown>(baseFeedbacks(professorId, atletaId), "PUT", { ...alvoDe(alvo), texto }, opcoes);

/** `DELETE .../feedbacks`: retira o feedback do aluno. O alvo vai na consulta. */
export const apagarFeedback = (professorId: number, atletaId: number, alvo: AlvoFeedback, opcoes: OpcoesCliente = {}) =>
  pedir<null>(`${baseFeedbacks(professorId, atletaId)}?${consulta(alvo)}`, "DELETE", undefined, opcoes);

/** `POST .../feedbacks/rascunho`: só no toque; nada é gravado. `texto` nulo é rascunho recusado (vem `mensagem`). */
export const pedirRascunho = (professorId: number, atletaId: number, alvo: AlvoFeedback, opcoes: OpcoesCliente = {}) =>
  pedir<Rascunho>(`${baseFeedbacks(professorId, atletaId)}/rascunho`, "POST", alvoDe(alvo), opcoes);
