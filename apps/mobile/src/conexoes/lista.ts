// Lista de conexões do atleta (#665, ADR 0018, itens 3 e 8; API dos PRs #684 e #685).
// Privacidade: nome do professor, versão do termo e o fato de estar conectado NUNCA vão para log, console nem mensagem de erro.
import type { components, OpcoesCliente, Resultado } from "@treino/api-client";

import { chamar } from "../checkin/api";

// Tipos do cliente gerado (PRs #684 e #685). `estado`: `ativo` vê os dados; `aguardando` é vínculo antigo do operador sem aceite; `termo_desatualizado`
// aceitou uma versão antiga; `revogado` é linha legada. `conectado_texto` ("Conectado desde 10/11/26") vem pronto e só nos ativos.
export type Vinculo = components["schemas"]["VinculoOut"];
export type EstadoVinculo = Vinculo["estado"];
/** A linha "Seu professor" do Início, pronta: o app só mostra (não monta frase). `acao` é "Digitar" sem conexão ativa e nulo nas outras. */
export type SeuProfessor = components["schemas"]["SeuProfessorOut"];
export type Conexoes = components["schemas"]["ProfessoresOut"];
export type TermoAtual = components["schemas"]["TermoOut"];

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
