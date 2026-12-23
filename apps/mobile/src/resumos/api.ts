// Resumos de semana e quinzena do atleta (#774, ADR 0019 item 6, adendo 25 da ADR 0004): `GET /atletas/{id}/resumos`, um período e `PUT .../visto` (#824).
// O `POST /feedback-ia` de período (#822) está em `src/feedbackAluno/api.ts`. A API falsa (`scripts/api-falsa-resumos.js`) segue o mesmo OpenAPI.
// Privacidade: o texto do professor e o da IA são dado de saúde. Nada deles vai para log, console, URL, armazenamento nem mensagem de erro.
import type { components, OpcoesCliente, Resultado } from "@treino/api-client";

import { chamar } from "../checkin/api";

/** Os tipos vêm do cliente gerado (`packages/api-client`, #824 e #825); nada é redeclarado aqui. */
export type ResumosOut = components["schemas"]["ResumosOut"];
/** Item da lista e `resumo_novo` (mesmo formato). `periodo_inicio` é a segunda-feira da primeira semana (AAAA-MM-DD); `periodo_texto` vem pronto ("Semana de 17/11 a 23/11"). */
export type ItemResumo = components["schemas"]["ResumoItemOut"];
export type Resumos = ResumosOut;
export type Escopo = ItemResumo["escopo"];
/** `GET /atletas/{id}/resumos/{escopo}/{periodo_inicio}`: o professor (lista) e a IA do período; `sem_treinos_texto` só sem treino (e então `feedback_ia` é `null`). */
export type Resumo = components["schemas"]["ResumoDoPeriodoOut"];

export const TITULO_RESUMO: Record<Escopo, string> = { semana: "Resumo da semana", quinzena: "Resumo da quinzena" };

/** Rota de um resumo no app. `gerar` marca a abertura pelo botão do cartão (o pedido sai ao abrir, e o "visto" espera a resposta). */
export const rotaDoResumo = (escopo: Escopo, inicio: string, gerar = false) => `/resumos/${escopo}/${inicio}${gerar ? "?gerar=1" : ""}`;

/** Chave de período válida na URL: o app não confia no que veio do endereço. */
export const periodoValido = (escopo: unknown, inicio: unknown): escopo is Escopo =>
  (escopo === "semana" || escopo === "quinzena") && typeof inicio === "string" && /^\d{4}-\d{2}-\d{2}$/.test(inicio);

const atleta = (id: number) => `/atletas/${encodeURIComponent(String(id))}`;
const periodo = (id: number, escopo: Escopo, inicio: string) => `${atleta(id)}/resumos/${escopo}/${encodeURIComponent(inicio)}`;
const json = { Accept: "application/json" };

/** `GET /atletas/{id}/resumos`: o `resumo_novo` (cartão do Início; a API decide) e a lista, mais recente primeiro. Corpo fora do formato é erro. */
export async function buscarResumos(atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<Resumos>> {
  const r = await chamar<Resumos>(`${atleta(atletaId)}/resumos`, { headers: json }, opcoes);
  if (!r.ok || (r.dados && Array.isArray(r.dados.itens))) return r;
  return { ok: false, erro: { tipo: "http", status: 200 } };
}

export const buscarResumoDoPeriodo = (atletaId: number, escopo: Escopo, inicio: string, opcoes: OpcoesCliente = {}): Promise<Resultado<Resumo>> =>
  chamar<Resumo>(periodo(atletaId, escopo, inicio), { headers: json }, opcoes);

/** `PUT .../visto`: o atleta abriu o resumo. Sem corpo, `204`. Só a abertura é gravada; não há "dispensar". */
export const marcarResumoVisto = (atletaId: number, escopo: Escopo, inicio: string, opcoes: OpcoesCliente = {}): Promise<Resultado<null>> =>
  chamar<null>(`${periodo(atletaId, escopo, inicio)}/visto`, { method: "PUT", headers: json }, opcoes, true);
