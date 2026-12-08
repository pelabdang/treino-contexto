// Leitura do atleta: feedback do professor, "Gerar feedback da IA" e resumos de semana e quinzena (#759, ADR 0019).
// CONTRATO SUPOSTO: a API ainda não existe (#755 e #756), então os tipos abaixo moram aqui e são provisórios. Quando o cliente gerado
// (packages/api-client) trouxer estes corpos, troque por `components["schemas"][...]`. Lista do que foi suposto: docs/modulos/mobile.md.
// Privacidade: o texto do professor e o da IA são dado de saúde. Nada deles vai para log, console, URL, armazenamento nem mensagem de erro.
import type { OpcoesCliente, Resultado } from "@treino/api-client";

import { chamar } from "../checkin/api";

export type Escopo = "semana" | "quinzena";

/** Um feedback escrito por um professor. `autor_texto` ("Carlos Exemplo · 25/11") e `editado_texto` ("editado em 26/11") vêm prontos. */
export type FeedbackProfessor = {
  texto: string;
  autor_texto?: string | null;
  enviado_em?: string | null;
  editado_texto?: string | null;
};

/**
 * O "da IA" do próprio atleta. Só `pronto` traz texto; qualquer outro estado (não pedido, desatualizado, indisponível) mostra o botão.
 * `origem_texto: "ia"` é a marca da ADR 0019: sem ela o texto não é mostrado.
 */
export type FeedbackIa = {
  estado: "nao_pedido" | "pronto" | "indisponivel";
  texto?: string | null;
  origem_texto?: string | null;
  /** Frase pronta da API quando não deu para gerar. */
  mensagem?: string | null;
};

export type LeituraFeedback = {
  /** Um item por professor que escreveu (o atleta pode ter mais de um). O app também aceita um objeto só. */
  feedback_professor?: FeedbackProfessor[] | FeedbackProfessor | null;
  /** `null`: treino não elegível (`multiesporte_pai`, `troca`) ou período sem treino: sem botão. */
  feedback_ia?: FeedbackIa | null;
};

export type ResumoItem = {
  escopo: Escopo;
  /** Segunda-feira da primeira semana (AAAA-MM-DD): com o `escopo`, é a chave do período (ADR 0019, item 6). */
  periodo_inicio: string;
  /** "Semana de 17/11 a 23/11". */
  periodo_texto: string;
  /** Há texto de professor neste período. */
  do_professor: boolean;
};

export type Resumos = { resumo_novo: ResumoItem | null; itens: ResumoItem[] };
export type Resumo = LeituraFeedback & Pick<ResumoItem, "escopo" | "periodo_inicio" | "periodo_texto">;

export const professoresDe = (v: LeituraFeedback["feedback_professor"]): FeedbackProfessor[] =>
  (Array.isArray(v) ? v : v ? [v] : []).filter((f) => !!f?.texto);

/** O texto da IA que pode ir à tela: pronto, com texto e com a marca. */
export const textoDaIa = (ia: FeedbackIa | null | undefined): string | null =>
  ia?.estado === "pronto" && ia.origem_texto === "ia" && ia.texto ? ia.texto : null;

/** A API já manda os campos novos? Sem nenhum dos dois, a tela do treino segue com o cartão antigo (ADR 0013). */
export const temLeituraNova = (corpo: object): boolean => "feedback_ia" in corpo || "feedback_professor" in corpo;

export const TITULO_RESUMO: Record<Escopo, string> = { semana: "Resumo da semana", quinzena: "Resumo da quinzena" };

const atleta = (id: number) => `/atletas/${encodeURIComponent(String(id))}`;
const periodo = (id: number, escopo: Escopo, inicio: string) => `${atleta(id)}/resumos/${escopo}/${encodeURIComponent(inicio)}`;
const json = { Accept: "application/json" };

/** `GET /atletas/{id}/resumos`: o resumo novo (cartão do Início, decidido pela API) e a lista, mais recente primeiro. */
export async function buscarResumos(atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<Resumos>> {
  const r = await chamar<Resumos>(`${atleta(atletaId)}/resumos`, { headers: json }, opcoes);
  if (!r.ok || Array.isArray(r.dados?.itens)) return r;
  return { ok: false, erro: { tipo: "http", status: 200 } };
}

export const buscarResumoDoPeriodo = (atletaId: number, escopo: Escopo, inicio: string, opcoes: OpcoesCliente = {}): Promise<Resultado<Resumo>> =>
  chamar<Resumo>(periodo(atletaId, escopo, inicio), { headers: json }, opcoes);

/** O atleta abriu o resumo (`resumo_visto`). Só a abertura é gravada: não há "dispensar". */
export const marcarResumoVisto = (atletaId: number, escopo: Escopo, inicio: string, opcoes: OpcoesCliente = {}): Promise<Resultado<null>> =>
  chamar<null>(`${periodo(atletaId, escopo, inicio)}/visto`, { method: "PUT", headers: json }, opcoes, true);

export type AlvoIa = { escopo: "treino"; atividade_id: number } | { escopo: Escopo; periodo_inicio: string };

export type ResultadoIa =
  | { ok: true; dados: FeedbackIa }
  | { ok: false; erro: { tipo: "rede" } | { tipo: "limite"; espere_texto: string | null } | { tipo: "http" } };

/** `POST /atletas/{id}/feedback-ia`: o toque em "Gerar feedback da IA". Nunca lança. `429` traz `espere_texto`. */
export async function gerarFeedbackIa(atletaId: number, alvo: AlvoIa, opcoes: OpcoesCliente = {}): Promise<ResultadoIa> {
  const base = (opcoes.baseUrl ?? "http://localhost:8000").replace(/\/+$/, "");
  try {
    const resposta = await (opcoes.fetch ?? fetch)(`${base}${atleta(atletaId)}/feedback-ia`, {
      method: "POST",
      headers: { ...json, "Content-Type": "application/json" },
      body: JSON.stringify(alvo),
    });
    if (resposta.status === 429) {
      const corpo = (await resposta.json().catch(() => null)) as { espere_texto?: unknown } | null;
      const espere = typeof corpo?.espere_texto === "string" && corpo.espere_texto ? corpo.espere_texto : null;
      return { ok: false, erro: { tipo: "limite", espere_texto: espere } };
    }
    if (!resposta.ok) return { ok: false, erro: { tipo: "http" } };
    try {
      return { ok: true, dados: (await resposta.json()) as FeedbackIa };
    } catch {
      return { ok: false, erro: { tipo: "http" } };
    }
  } catch {
    return { ok: false, erro: { tipo: "rede" } };
  }
}
