// Alunos e convites do professor (#666, ADR 0018, item 8). Convites: contrato real do PR #678 (`GET`, `DELETE`). Alunos e desfazer: contrato da ADR
// (rotas da #661, ainda sem API). Os tipos estão aqui porque o cliente gerado ainda não os traz; trocar pelos gerados quando entrarem.
// Privacidade: nome do aluno, etiqueta e corpo das respostas NUNCA vão para log, console nem mensagem de erro. O código do convite não existe aqui
// (a API só o mostra na criação, e a lista nunca o traz).
import type { OpcoesCliente, Resultado } from "@treino/api-client";

import { chamar } from "../checkin/api";

export type EstadoConvite = "aberto" | "usado" | "cancelado" | "vencido";
export type Convite = { convite_id: number; estado: EstadoConvite; criado_em: string; expira_em: string; etiqueta?: string | null };
export type Aluno = { atleta_id: number; nome: string; conectado_desde?: string | null; ultimo_treino_texto?: string | null };

const professor = (id: number) => `/professores/${encodeURIComponent(String(id))}`;
const json = { Accept: "application/json" };

/** `GET /professores/{id}/convites?estado=aberto`: lista simples, sem o código; etiqueta só nos abertos. */
export const listarConvitesAbertos = (professorId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<Convite[]>> =>
  chamar<Convite[]>(`${professor(professorId)}/convites?estado=aberto`, { headers: json }, opcoes);

/** `DELETE /professores/{id}/convites/{convite_id}` (204). `404` `convite_inexistente`: já não existe; `409` `convite_nao_aberto`: já não está aberto. */
export const cancelarConvite = (professorId: number, conviteId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<null>> =>
  chamar<null>(`${professor(professorId)}/convites/${encodeURIComponent(String(conviteId))}`, { method: "DELETE", headers: json }, opcoes, true);

/** `GET /professores/{id}/alunos`: só as conexões vivas. Aceita a lista direta ou `{ alunos: [...] }`. */
export async function listarAlunos(professorId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<Aluno[]>> {
  const r = await chamar<Aluno[] | { alunos?: Aluno[] }>(`${professor(professorId)}/alunos`, { headers: json }, opcoes);
  if (!r.ok) return r;
  const lista = Array.isArray(r.dados) ? r.dados : r.dados?.alunos;
  return Array.isArray(lista) ? { ok: true, dados: lista } : { ok: false, erro: { tipo: "http", status: 200 } };
}

/** `DELETE /professores/{id}/alunos/{atleta_id}` (204): apaga a conexão. `404`: já não existe. */
export const desfazerConexao = (professorId: number, atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<null>> =>
  chamar<null>(`${professor(professorId)}/alunos/${encodeURIComponent(String(atletaId))}`, { method: "DELETE", headers: json }, opcoes, true);

/** Alfabética (pt-BR), como a spec pede para achar rápido. */
export const porNome = (alunos: Aluno[]): Aluno[] => [...alunos].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));

export function iniciais(nome: string): string {
  const p = nome.trim().split(/\s+/).filter(Boolean);
  if (p.length === 0) return "?";
  return (p[0][0] + (p.length > 1 ? p[p.length - 1][0] : "")).toUpperCase();
}

/** "30/11, 14:20" no fuso do aparelho; a validade em si (`expira_em`) é da API, o app só formata. */
export function validadeCurta(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mi = String(d.getMinutes()).padStart(2, "0");
  return `${dd}/${mm}, ${hh}:${mi}`;
}
