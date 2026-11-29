// Conexões por código de convite, lado do atleta (#664, ADR 0018, itens 2, 5 e 8). Os tipos estão aqui porque o cliente gerado ainda não traz as
// rotas novas (#660 e #662); quando entrarem, troque os tipos por `components["schemas"][...]` e mantenha as funções.
// Privacidade: o código, o nome do professor e o corpo das respostas NUNCA vão para log, console, endereço da tela nem mensagem de erro.
import type { OpcoesCliente } from "@treino/api-client";

const BASE_PADRAO = "http://localhost:8000";

export type Escopo = { ve: string[]; nao_ve: string[] };
export type TermoConvite = { versao: string; provisorio: boolean; texto: string; escopo: Escopo };
/** `200` de `POST /atletas/{id}/convites/consulta`: só o nome de quem convidou e o termo. Nada é criado nem consumido. */
export type ConsultaConvite = { professor: { nome: string }; termo: TermoConvite };

/** Por que a chamada falhou, já no vocabulário da tela. `espere` é o texto pronto da API (`espere_texto`), nunca calculado aqui. */
export type MotivoErro =
  | { tipo: "convite_invalido" }
  | { tipo: "muitas_tentativas"; espere?: string }
  | { tipo: "ja_conectado" }
  | { tipo: "termo_desatualizado" }
  | { tipo: "rede" }
  | { tipo: "servidor" };
export type Retorno<T> = { ok: true; dados: T } | { ok: false; erro: MotivoErro };

const atleta = (id: number) => `/atletas/${encodeURIComponent(String(id))}`;

/** Tira tudo que não é letra ou dígito, passa para maiúsculas e corta em 8 (o servidor também ignora hífen e espaço). */
export const normalizarCodigo = (texto: string): string => texto.replace(/[^A-Za-z0-9]/g, "").toUpperCase().slice(0, 8);
/** `XXXX-XXXX` (o hífen aparece depois do quarto caractere). */
export const formatarCodigo = (normalizado: string): string => (normalizado.length > 4 ? `${normalizado.slice(0, 4)}-${normalizado.slice(4)}` : normalizado);
export const codigoCompleto = (texto: string): boolean => normalizarCodigo(texto).length === 8;

/** Lê o identificador do erro (`convite_invalido`, `ja_conectado`...) nos formatos que o FastAPI costuma usar. */
function identificador(corpo: unknown): string | null {
  if (!corpo || typeof corpo !== "object") return null;
  const c = corpo as Record<string, unknown>;
  const d = c.detail;
  for (const v of [d, c.codigo, c.erro, c.type]) if (typeof v === "string") return v;
  if (d && typeof d === "object" && !Array.isArray(d)) {
    const o = d as Record<string, unknown>;
    for (const v of [o.codigo, o.erro, o.type]) if (typeof v === "string") return v;
  }
  if (Array.isArray(d) && d[0] && typeof d[0] === "object" && typeof (d[0] as Record<string, unknown>).type === "string") return (d[0] as { type: string }).type;
  return null;
}
function textoDeEspera(corpo: unknown): string | undefined {
  if (!corpo || typeof corpo !== "object") return undefined;
  const c = corpo as Record<string, unknown>;
  const d = c.detail && typeof c.detail === "object" && !Array.isArray(c.detail) ? (c.detail as Record<string, unknown>) : {};
  const t = c.espere_texto ?? d.espere_texto;
  return typeof t === "string" && t.trim() ? t : undefined;
}

/** Traduz status e corpo da ADR 0018 (itens 2 e 5). `404` é sempre `convite_invalido`, qualquer que seja o corpo (resposta uniforme). */
export function classificarErro(status: number, corpo: unknown): MotivoErro {
  if (status === 404) return { tipo: "convite_invalido" };
  if (status === 429) return { tipo: "muitas_tentativas", espere: textoDeEspera(corpo) };
  if (status === 409) {
    const id = identificador(corpo);
    if (id === "ja_conectado") return { tipo: "ja_conectado" };
    if (id === "termo_desatualizado") return { tipo: "termo_desatualizado" };
  }
  return { tipo: "servidor" };
}

async function postar<T>(caminho: string, corpo: unknown, opcoes: OpcoesCliente): Promise<Retorno<T>> {
  const base = (opcoes.baseUrl ?? BASE_PADRAO).replace(/\/+$/, "");
  let r: Response;
  try {
    r = await (opcoes.fetch ?? fetch)(`${base}${caminho}`, {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(corpo),
    });
  } catch {
    return { ok: false, erro: { tipo: "rede" } };
  }
  let json: unknown = null;
  try {
    json = await r.json();
  } catch {
    // corpo vazio ou que não é JSON
  }
  if (r.ok) return json === null ? { ok: false, erro: { tipo: "servidor" } } : { ok: true, dados: json as T };
  return { ok: false, erro: classificarErro(r.status, json) };
}

/** `POST /atletas/{id}/convites/consulta`: o código vai só no corpo, nunca no caminho. Falha conta na janela de 5 em 15 minutos. */
export const consultarConvite = (atletaId: number, codigo: string, opcoes: OpcoesCliente = {}): Promise<Retorno<ConsultaConvite>> =>
  postar<ConsultaConvite>(`${atleta(atletaId)}/convites/consulta`, { codigo: normalizarCodigo(codigo) }, opcoes);

/** `POST /atletas/{id}/conexoes` (201): cria o vínculo e grava o consentimento com a versão lida, numa transação só. */
export const aceitarConvite = (atletaId: number, codigo: string, termoVersao: string, opcoes: OpcoesCliente = {}): Promise<Retorno<unknown>> =>
  postar<unknown>(`${atleta(atletaId)}/conexoes`, { codigo: normalizarCodigo(codigo), termo_versao: termoVersao }, opcoes);
