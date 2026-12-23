// Leitura do atleta: feedback do professor e "Gerar feedback da IA" no treino (#759, ADR 0019). Contrato da API real (PR #771 e #772):
// `feedback_professor` (lista) e `feedback_ia` no treino, e `POST /atletas/{id}/feedback-ia` só com `escopo: "treino"`. Os tipos moram aqui até o
// cliente gerado (packages/api-client) trazer estes corpos. Resumos de semana e quinzena: `src/resumos/api.ts` (#774).
// Privacidade: o texto do professor e o da IA são dado de saúde. Nada deles vai para log, console, URL, armazenamento nem mensagem de erro.
import type { OpcoesCliente } from "@treino/api-client";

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
  estado: "nao_pedido" | "pronto" | "desatualizado" | "indisponivel";
  texto?: string | null;
  origem_texto?: string | null;
  rodape_texto?: string | null;
  /** Frase pronta da API quando não deu para gerar (só em `indisponivel`). */
  mensagem?: string | null;
  /** Só em `indisponivel`; o app não o mostra. */
  motivo?: string | null;
};

export type LeituraFeedback = {
  /** Um item por professor que escreveu (o atleta pode ter mais de um). O app também aceita um objeto só. */
  feedback_professor?: FeedbackProfessor[] | FeedbackProfessor | null;
  /** `null`: treino não elegível (`multiesporte_pai`, `troca`) ou período sem treino: sem botão. */
  feedback_ia?: FeedbackIa | null;
};

export const professoresDe = (v: LeituraFeedback["feedback_professor"]): FeedbackProfessor[] =>
  (Array.isArray(v) ? v : v ? [v] : []).filter((f) => !!f?.texto);

/** O texto da IA que pode ir à tela: pronto, com texto e com a marca. */
export const textoDaIa = (ia: FeedbackIa | null | undefined): string | null =>
  ia?.estado === "pronto" && ia.origem_texto === "ia" && ia.texto ? ia.texto : null;

/** A API já manda os campos novos? Sem nenhum dos dois, a tela do treino segue com o cartão antigo (ADR 0013). */
export const temLeituraNova = (corpo: object): boolean => "feedback_ia" in corpo || "feedback_professor" in corpo;

const atleta = (id: number) => `/atletas/${encodeURIComponent(String(id))}`;
const json = { Accept: "application/json" };

/** O alvo do pedido (adendo 25 da ADR 0004): um treino, ou um período pela segunda-feira da primeira semana. O `PedidoFeedbackIaIn` do cliente gerado só tem `treino` até a #825. */
export type AlvoIa = { escopo: "treino"; atividade_id: number } | { escopo: "semana" | "quinzena"; periodo_inicio: string };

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
