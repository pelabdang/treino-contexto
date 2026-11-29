// Gerar convite (#667, ADR 0018, itens 1 e 8; API no PR #678): `POST /professores/{id}/convites`. Tipos escritos à mão até o cliente regerado trazer os do #678.
// Privacidade: o código só existe na resposta do POST e na tela logo depois; a etiqueta (nome do aluno) só vai no corpo. Nada disso vai para log, console,
// endereço, texto de erro nem texto de compartilhar (o compartilhar leva o código, de propósito, e nunca a etiqueta).
import type { OpcoesCliente } from "@treino/api-client";

const BASE_PADRAO = "http://localhost:8000";

export const ETIQUETA_MAX = 40;
/** Nome do app no texto de compartilhar: decisão do Angelo (29/11). Uma constante só, para trocar num lugar se a marca mudar. */
export const NOME_DO_APP = "Pulso";

/** `expira_texto` vem pronto da API ("Vale até 30/11, 14:20", horário de São Paulo): o app não formata nem calcula data. */
export type ConviteCriado = { convite_id: number; codigo: string; expira_em: string; expira_texto: string };

export type ErroGerar =
  | { tipo: "rede" }
  | { tipo: "limite_abertos" }
  | { tipo: "muitos_por_hora"; espere?: string }
  | { tipo: "sem_acesso" }
  | { tipo: "resposta_perdida" }
  | { tipo: "servidor" };
export type RetornoGerar = { ok: true; dados: ConviteCriado } | { ok: false; erro: ErroGerar };

const ehConvite = (j: unknown): j is ConviteCriado => {
  const c = j as Partial<ConviteCriado> | null;
  return !!c && typeof c.codigo === "string" && c.codigo.length > 0 && typeof c.expira_em === "string" && typeof c.expira_texto === "string" && c.expira_texto.length > 0 && typeof c.convite_id === "number";
};

/** `201`: `{convite_id, codigo, expira_em, expira_texto}`. `409`: 20 abertos; `429`: 10 por hora, com `espere_texto` pronto; `404`: conta que não é de professor. */
export async function gerarConvite(professorId: number, etiqueta: string, opcoes: OpcoesCliente = {}): Promise<RetornoGerar> {
  const base = (opcoes.baseUrl ?? BASE_PADRAO).replace(/\/+$/, "");
  const nome = etiqueta.trim().slice(0, ETIQUETA_MAX);
  let r: Response;
  try {
    r = await (opcoes.fetch ?? fetch)(`${base}/professores/${encodeURIComponent(String(professorId))}/convites`, {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(nome ? { etiqueta: nome } : {}),
    });
  } catch {
    return { ok: false, erro: { tipo: "rede" } };
  }
  let corpo: unknown = null;
  try {
    corpo = await r.json();
  } catch {
    // sem corpo legível
  }
  if (r.ok) return ehConvite(corpo) ? { ok: true, dados: corpo } : { ok: false, erro: { tipo: "resposta_perdida" } };
  if (r.status === 409) return { ok: false, erro: { tipo: "limite_abertos" } };
  if (r.status === 404) return { ok: false, erro: { tipo: "sem_acesso" } };
  if (r.status === 429) {
    const t = (corpo as { espere_texto?: unknown } | null)?.espere_texto;
    return { ok: false, erro: { tipo: "muitos_por_hora", espere: typeof t === "string" && t.trim() ? t : undefined } };
  }
  return { ok: false, erro: { tipo: "servidor" } };
}

/** A frase pronta da spec, sem etiqueta nem nome de aluno e sem dado de saúde. */
export const textoParaCompartilhar = (codigo: string, expiraTexto: string): string =>
  `Seu código para conectar ao meu acompanhamento no ${NOME_DO_APP}: ${codigo}. ${expiraTexto}.`;

/** O leitor de tela lê o código caractere a caractere: "K, 7, M, 2, 9, Q, X, D". */
export const codigoSoletrado = (codigo: string): string => codigo.replace(/[^A-Za-z0-9]/g, "").split("").join(", ");
