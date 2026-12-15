// Feedback do professor de semana e quinzena (#773, adendo 25 da ADR 0004, spec docs/design/telas/feedback-professor.md, Parte 4).
// TIPAGEM LOCAL E ISOLADA NESTE MÓDULO: o `schema.d.ts` já traz `TelaFeedbackOut` com os campos de período, mas o `GET` de período (#820), o
// rascunho de período (#823) e o contrato do professor (#833) ainda não estão na API real; quando o cliente for regerado, é só trocar os tipos
// daqui (ver a checagem de compatibilidade no fim). O app não calcula período, janela nem número: mostra o que a API manda.
// Privacidade: o texto do professor, o rascunho e o texto da IA NUNCA vão para log, console, endereço, armazenamento nem mensagem de erro.
import type { components, OpcoesCliente } from "@treino/api-client";

import { baseFeedbacks, pedir, type DadosTelaFeedback, type Rascunho, type RetornoFeedback } from "./api";

export type EscopoPeriodo = "semana" | "quinzena";

/** `PeriodoOut`: a chave é `periodo_inicio` (a segunda, `AAAA-MM-DD`); `periodo_texto` vem pronto ("Semana de 08/12 a 14/12"). */
export type PeriodoItem = { periodo_inicio: string; periodo_texto: string };

/** `ResumoPeriodoOut`: frases neutras (até 90 caracteres cada), ou `frases = []` e `sem_treinos_texto`. */
export type ResumoPeriodo = { frases: string[]; sem_treinos_texto?: string | null };

/** `TelaFeedbackOut` no escopo de período: o de treino mais o que o adendo 25 acrescenta. */
export type DadosTelaPeriodo = DadosTelaFeedback & {
  escopo?: "treino" | EscopoPeriodo;
  periodo_inicio?: string | null;
  periodos?: PeriodoItem[] | null;
  periodos_enviados?: PeriodoItem[] | null;
  resumo_periodo?: ResumoPeriodo | null;
};

/** O alvo: o escopo e, se o professor escolheu, o `periodo_inicio`; sem ele a API devolve o último período fechado. */
export type AlvoPeriodo = { escopo: EscopoPeriodo; periodoInicio?: string | null };

const consulta = (alvo: AlvoPeriodo) => {
  const p = new URLSearchParams({ escopo: alvo.escopo });
  if (alvo.periodoInicio) p.set("periodo_inicio", alvo.periodoInicio);
  return p.toString();
};
const corpo = (alvo: AlvoPeriodo) => ({ escopo: alvo.escopo, periodo_inicio: alvo.periodoInicio ?? null });

/** `GET .../feedbacks?escopo=semana|quinzena[&periodo_inicio=]`: tudo o que a tela de período mostra. */
export const buscarTelaPeriodo = (professorId: number, atletaId: number, alvo: AlvoPeriodo, opcoes: OpcoesCliente = {}): Promise<RetornoFeedback<DadosTelaPeriodo>> =>
  pedir<DadosTelaPeriodo>(`${baseFeedbacks(professorId, atletaId)}?${consulta(alvo)}`, "GET", undefined, opcoes);

/** `PUT`: envia ou substitui o texto do período. O texto vai só no corpo. */
export const enviarPeriodo = (professorId: number, atletaId: number, alvo: AlvoPeriodo, texto: string, opcoes: OpcoesCliente = {}) =>
  pedir<unknown>(baseFeedbacks(professorId, atletaId), "PUT", { ...corpo(alvo), texto }, opcoes);

/** `DELETE`: `204`, também sem texto. O alvo vai na consulta. */
export const apagarPeriodo = (professorId: number, atletaId: number, alvo: AlvoPeriodo, opcoes: OpcoesCliente = {}) =>
  pedir<null>(`${baseFeedbacks(professorId, atletaId)}?${consulta(alvo)}`, "DELETE", undefined, opcoes);

/** `POST .../rascunho` de período: só no toque; nada é gravado. */
export const pedirRascunhoPeriodo = (professorId: number, atletaId: number, alvo: AlvoPeriodo, opcoes: OpcoesCliente = {}) =>
  pedir<Rascunho>(`${baseFeedbacks(professorId, atletaId)}/rascunho`, "POST", corpo(alvo), opcoes);

/** "1.000": separador de milhar fixo em pt-BR, sem depender do `Intl` do aparelho. */
export const milhar = (n: number): string => String(Math.trunc(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");

/** Códigos de `422` que a tela trata de forma própria (adendo 25). */
export const CODIGOS_422 = { periodoInvalido: "periodo_invalido", semTreino: "periodo_sem_treino", textoLongo: "texto_longo", textoVazio: "texto_vazio" };

// Checagem só de tipos: o `TelaFeedbackOut` gerado tem de caber no tipo local. Se o cliente regerado divergir, o `tsc` aponta aqui.
export const _confereComOCliente = (g: components["schemas"]["TelaFeedbackOut"]): DadosTelaPeriodo => g;
