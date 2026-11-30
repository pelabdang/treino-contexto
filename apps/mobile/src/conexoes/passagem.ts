// Passagem entre as telas do fluxo (digitar, aceitar, lista). O código de convite é credencial de curto prazo: não pode ir no endereço
// (nem na barra do navegador, nem no histórico), então fica só em memória, aqui, e morre ao recarregar a página ou ao sair do fluxo.
import type { ConsultaConvite } from "./api";

export type Aviso = { tipo: "conectado"; nome: string } | { tipo: "ja_conectado"; nome: string } | { tipo: "venceu" } | { tipo: "desfeita"; nome: string };

type Estado = { codigo: string; consulta: ConsultaConvite | null; aviso: Aviso | null };
let estado: Estado = { codigo: "", consulta: null, aviso: null };

/** Nome do aluno aberto na ficha, só em memória, para os títulos do chat do professor (o nome nunca vai ao endereço nem ao título da aba). */
const nomes = new Map<number, string>();
export const guardarNomeDoAluno = (atletaId: number, nome: string) => void nomes.set(atletaId, nome);
export const nomeDoAluno = (atletaId: number): string => nomes.get(atletaId) ?? "";

export const guardarConsulta = (codigo: string, consulta: ConsultaConvite) => {
  estado = { ...estado, codigo, consulta };
};
export const consultaGuardada = () => (estado.consulta ? { codigo: estado.codigo, consulta: estado.consulta } : null);
export const limparConsulta = () => {
  estado = { ...estado, codigo: "", consulta: null };
};
export const deixarAviso = (aviso: Aviso) => {
  estado = { ...estado, aviso };
};
/** Lê o aviso uma vez só: depois de mostrado, some. */
export const tirarAviso = (): Aviso | null => {
  const a = estado.aviso;
  estado = { ...estado, aviso: null };
  return a;
};
export const limparTudo = () => {
  nomes.clear();
  estado = { codigo: "", consulta: null, aviso: null };
};
