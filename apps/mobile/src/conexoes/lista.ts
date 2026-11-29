// Lista de conexões do atleta (#665, ADR 0018, itens 3 e 8; API do PR #684). Tipos escritos à mão até o cliente regerado trazer os do #684.
// Privacidade: nome do professor, versão do termo e o fato de estar conectado NUNCA vão para log, console nem mensagem de erro.
import type { OpcoesCliente, Resultado } from "@treino/api-client";

import { chamar } from "../checkin/api";

/** `ativo` vê os dados; `aguardando` é vínculo antigo do operador sem aceite; `termo_desatualizado` aceitou uma versão antiga; `revogado` é linha legada. */
export type EstadoVinculo = "ativo" | "aguardando" | "termo_desatualizado" | "revogado";
export type Vinculo = {
  professor_id: number;
  nome: string;
  estado: EstadoVinculo;
  termo_versao?: string | null;
  consentimento_em?: string | null;
};
/** A linha "Seu professor" do Início, pronta: o app só mostra (não monta frase). `acao` é "Digitar" sem conexão ativa e nulo nas outras. */
export type SeuProfessor = { texto: string; rotulo_falado: string; quantidade: number; acao?: string | null };
export type Conexoes = { atleta_id: number; termo_vigente: string; professores: Vinculo[]; seu_professor: SeuProfessor };
export type TermoAtual = { versao: string; provisorio?: boolean; texto: string; escopo?: { ve: string[]; nao_ve: string[] } };

const atleta = (id: number) => `/atletas/${encodeURIComponent(String(id))}`;
const json = { Accept: "application/json" };

const valida = (d: unknown): d is Conexoes => {
  const c = d as Partial<Conexoes> | null;
  return !!c && Array.isArray(c.professores) && !!c.seu_professor && typeof c.seu_professor.texto === "string";
};

/** `GET /atletas/{id}/professores`: só as conexões que existem, em ordem de nome, mais a linha pronta do Início. Resposta sem esse formato é erro. */
export async function buscarConexoes(atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<Conexoes>> {
  const r = await chamar<Conexoes>(`${atleta(atletaId)}/professores`, { headers: json }, opcoes);
  if (!r.ok) return r;
  return valida(r.dados) ? r : { ok: false, erro: { tipo: "http", status: 200 } };
}

/** `DELETE /atletas/{id}/conexoes/{professor_id}` (204): apaga a conexão, efeito imediato, sem aviso ao professor. `404`: já não existia. */
export const desconectar = (atletaId: number, professorId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<null>> =>
  chamar<null>(`${atleta(atletaId)}/conexoes/${encodeURIComponent(String(professorId))}`, { method: "DELETE", headers: json }, opcoes, true);

/** `GET /termo-de-consentimento`: versão e texto (e, com o `termo@1`, as listas `escopo`). */
export const buscarTermoAtual = (opcoes: OpcoesCliente = {}): Promise<Resultado<TermoAtual>> =>
  chamar<TermoAtual>("/termo-de-consentimento", { headers: json }, opcoes);

/** Só as conexões que contam como cartão (a linha legada `revogado` já não é conexão). */
export const cartoes = (v: Vinculo[]): Vinculo[] => v.filter((x) => x.estado !== "revogado");
