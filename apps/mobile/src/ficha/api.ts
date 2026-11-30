// Ficha do aluno, leitura do professor (#708, ADR 0018 item 6, Meta 16). Rotas sob `/professores/{id}/alunos/{atleta_id}/...`: resumo de 14 dias, treinos, um
// treino e a semana-padrão. Os corpos de treinos, treino e semana são os MESMOS do atleta (os serviços são reusados); só o `resumo` é novo.
// Tipos escritos à mão no contrato combinado com a Duda (PR #720, #704); trocar pelos gerados (`ResumoOut`, `RecuperacaoResumoOut`, `CheckinResumoOut`, `SemanaPadraoFichaOut`) quando o cliente entrar.
// Sem Evolução e sem conversas do atleta. Privacidade: nome, check-in, observação e corpo das respostas NUNCA vão para log, console, URL nem mensagem de erro.
import type { Atividade, OpcoesCliente, Resultado, SemanaPadrao, SerieCarga } from "@treino/api-client";

import { chamar } from "../checkin/api";
import type { FiltroTreinos, ListaTreinos } from "../treinos/api";

/** Um check-in recente (só treinos COM check-in): data, modalidade, PSE e sensação prontas, atalhos em palavras. A `observacao_texto` NÃO entra em lista: só no treino aberto. */
export type CheckinRecente = {
  atividade_id: number;
  data_texto: string;
  modalidade: string;
  pse_texto?: string | null;
  sensacao_texto?: string | null;
  atalhos: { chave: string; texto: string }[];
  observacao_texto?: string | null;
};
/** Recuperação diária já formatada pela API (ADR 0014): `noites[].medidas[]` com texto pronto; sem dado, `estado: "sem_dados"` e `motivo_texto`. */
export type MedidaRecuperacao = { chave: string; rotulo: string; estado?: string | null; valor_texto?: string | null; normal_texto?: string | null; diferenca_texto?: string | null; texto?: string | null };
export type RecuperacaoResumo = { versao?: string; estado: "ok" | "sem_dados"; motivo_texto?: string | null; noites: { data_texto: string; medidas: MedidaRecuperacao[] }[] };
export type ResumoAluno = {
  atleta_id: number;
  nome: string;
  /** "Conectado desde 10/11/26": pronto (a data é da API). */
  conectado_texto: string;
  /** "Últimos 14 dias": título do cartão da quinzena. */
  periodo_texto?: string | null;
  /** Aluno que nunca sincronizou: a seção Resumo mostra só `sem_treinos_texto`, neutro (sem nome nem gênero). */
  sem_treinos: boolean;
  sem_treinos_texto?: string | null;
  ultimo_treino_texto?: string | null;
  /** O mesmo corpo de `GET /atletas/{id}/carga?ultimos=14`. */
  carga: SerieCarga;
  recuperacao: RecuperacaoResumo;
  checkins_recentes: CheckinRecente[];
};
/** O corpo do atleta, mais o texto pronto "Atualizada em dd/mm/aa" (ou nulo). */
export type SemanaDoAluno = SemanaPadrao & { atualizada_texto?: string | null };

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
