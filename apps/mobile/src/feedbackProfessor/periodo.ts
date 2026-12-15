// Feedback do professor de semana e quinzena (#773, adendo 25 da ADR 0004, spec docs/design/telas/feedback-professor.md, Parte 4).
// Os tipos vêm do cliente regerado (#833): `TelaFeedbackOut`, `PeriodoOut` e `ResumoPeriodoOut`. O app não calcula período, janela nem número:
// mostra o que o `GET .../feedbacks` manda.
// Privacidade: o texto do professor, o rascunho e o texto da IA NUNCA vão para log, console, endereço, armazenamento nem mensagem de erro.
import type { components, OpcoesCliente } from "@treino/api-client";

import { baseFeedbacks, pedir, type Rascunho, type RetornoFeedback } from "./api";

export type EscopoPeriodo = "semana" | "quinzena";

/** `PeriodoOut`: a chave é `periodo_inicio` (a segunda, `AAAA-MM-DD`); `periodo_texto` vem pronto ("Semana de 08/12 a 14/12"). */
export type PeriodoItem = components["schemas"]["PeriodoOut"];

/** `ResumoPeriodoOut`: frases neutras (até 90 caracteres cada), ou `frases = []` e `sem_treinos_texto`. */
export type ResumoPeriodo = components["schemas"]["ResumoPeriodoOut"];

/** `TelaFeedbackOut` lido no escopo de período. */
export type DadosTelaPeriodo = components["schemas"]["TelaFeedbackOut"];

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
