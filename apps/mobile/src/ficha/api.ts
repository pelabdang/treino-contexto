// Ficha do aluno, leitura do professor (#708, ADR 0018 item 6, Meta 16). Rotas sob `/professores/{id}/alunos/{atleta_id}/...`: resumo de 14 dias, treinos, um
// treino e a semana-padrão. Os corpos de treinos, treino e semana são os MESMOS do atleta (os serviços são reusados); só o `resumo` é novo.
// Sem Evolução e sem conversas do atleta. Privacidade: nome, check-in, observação e corpo das respostas NUNCA vão para log, console, URL nem mensagem de erro.
import type { Atividade, components, OpcoesCliente, Resultado } from "@treino/api-client";

import { chamar } from "../checkin/api";
import type { FiltroTreinos, ListaTreinos } from "../treinos/api";

// Tipos do cliente gerado (PR #720, #704): `ResumoOut`, `RecuperacaoResumoOut`, `CheckinResumoOut` e `SemanaPadraoFichaOut`.
/** Um check-in recente (só treinos COM check-in): data, modalidade, PSE e sensação prontas, atalhos em palavras. A `observacao_texto` NÃO entra em lista: só no treino aberto. */
export type CheckinRecente = components["schemas"]["CheckinResumoOut"];
/** Recuperação diária já formatada pela API (ADR 0014): `noites[].medidas[]` com texto pronto; sem dado, `estado: "sem_dados"` e `motivo_texto`. */
export type RecuperacaoResumo = components["schemas"]["RecuperacaoResumoOut"];
export type MedidaRecuperacao = components["schemas"]["NoiteMedidaOut"];
/** Resumo do aluno: nome, "Conectado desde ...", título do cartão, frase de análise e recuperação, tudo pronto; `sem_treinos_texto` neutro, sem nome nem gênero. */
export type ResumoAluno = components["schemas"]["ResumoOut"];
/** O corpo do atleta, mais o texto pronto "Atualizada em dd/mm/aa" (nulo sem plano). */
export type SemanaDoAluno = components["schemas"]["SemanaPadraoFichaOut"];

const base = (professorId: number, atletaId: number) => `/professores/${encodeURIComponent(String(professorId))}/alunos/${encodeURIComponent(String(atletaId))}`;
const json = { Accept: "application/json" };

export const buscarResumo = (professorId: number, atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<ResumoAluno>> =>
  chamar<ResumoAluno>(`${base(professorId, atletaId)}/resumo`, { headers: json }, opcoes);

export function buscarTreinosDoAluno(professorId: number, atletaId: number, filtro: FiltroTreinos = {}, opcoes: OpcoesCliente = {}): Promise<Resultado<ListaTreinos>> {
  const q = new URLSearchParams();
  if (filtro.limite) q.set("limite", String(filtro.limite));
  if (filtro.antesDe) q.set("antes_de", filtro.antesDe);
  if (filtro.modalidade) q.set("modalidade", filtro.modalidade);
  const texto = q.toString();
  return chamar<ListaTreinos>(`${base(professorId, atletaId)}/treinos${texto ? `?${texto}` : ""}`, { headers: json }, opcoes);
}

export const buscarTreinoDoAluno = (professorId: number, atletaId: number, atividadeId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<Atividade>> =>
  chamar<Atividade>(`${base(professorId, atletaId)}/treinos/${encodeURIComponent(String(atividadeId))}`, { headers: json }, opcoes);

export const buscarSemanaDoAluno = (professorId: number, atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<SemanaDoAluno>> =>
  chamar<SemanaDoAluno>(`${base(professorId, atletaId)}/semana-padrao`, { headers: json }, opcoes);

/** `404` de aluno (resumo, lista, semana) é sempre "Esta conexão foi desfeita": a API não diz se o aluno existiu (uniforme da ADR 0018). */
export const conexaoDesfeita = (erro: { tipo: string }): boolean => erro.tipo === "nao_encontrado";

/** No treino: `404` com `detail[0].type = atleta_nao_encontrado` é conexão desfeita; "atividade não encontrada" (treino de outro aluno ou que não existe) não é. */
export function conexaoDesfeitaNoTreino(erro: { tipo: string; detalhe?: unknown }): boolean {
  if (erro.tipo !== "nao_encontrado") return false;
  return JSON.stringify((erro.detalhe as { detail?: unknown } | undefined)?.detail ?? "").includes("atleta_nao_encontrado");
}

/** Primeiro nome, só para o botão "Perguntar sobre Ana". */
export const primeiroNome = (nome: string): string => nome.trim().split(/\s+/)[0] || nome;
