// Cliente da API treino-contexto. Os tipos vêm de `schema.d.ts`, gerado do OpenAPI (docs/modulos/api-client.md).
// Não formata pace nem escolhe escala: tudo vem pronto da API (ADR 0004).
import type { components, operations } from "./schema";

export type { components, operations } from "./schema";

export type CatalogoSeries = components["schemas"]["CatalogoSeriesOut"];
export type SerieCatalogo = components["schemas"]["SerieCatalogoOut"];
export type SerieEvolucao = components["schemas"]["SerieEvolucaoOut"];
export type PontoSerie = components["schemas"]["PontoSerieOut"];
export type PeriodoSerie = SerieEvolucao["periodo"];
export type CartoesInicio = components["schemas"]["CartoesOut"];
export type CartaoInicio = components["schemas"]["CartaoOut"];
export type EvolucaoTiros1km = components["schemas"]["EvolucaoTiros1km"];
export type SessaoTiros = components["schemas"]["SessaoOut"];
export type TiroSessao = components["schemas"]["TiroOut"];
export type RespostaUploadFit = components["schemas"]["UploadFitOut"];
export type Atividade = components["schemas"]["AtividadeOut"];
/** Clima da atividade: `estado` e, só em `ok`, `temperatura_c`, `sensacao_c`, `umidade_pct` e `vento_kmh` (ADR 0007). */
export type ClimaAtividade = components["schemas"]["ClimaOut"];
export type EstadoClima = ClimaAtividade["estado"];
/** Blocos e esforços da atividade (ADR 0008): `versao`, `referencia_da_atividade`, `treino_chave` e `blocos`. */
export type EsforcosAtividade = components["schemas"]["EsforcosOut"];
/** Um bloco do treino, com textos prontos (`duracao`, `distancia`, `pace` ou `velocidade`, `faixa_rotulo`). */
export type BlocoEsforco = components["schemas"]["BlocoOut"];
// Treino de transição (#170, ADR 0009): só os tipos; as funções nascem com a tela.
export type TransicaoAtividade = components["schemas"]["TransicaoOut"];
export type TreinosDeTransicao = components["schemas"]["TreinosDeTransicaoOut"];
export type GrupoTransicao = components["schemas"]["GrupoOut"];
export type ParteTransicao = components["schemas"]["ParteOut"];
export type ComparacaoTransicao = components["schemas"]["ComparacaoOut"];
export type CargaAtividade = components["schemas"]["CargaAtividadeOut"];
export type SerieCarga = components["schemas"]["CargaSerieOut"];
export type DiaCarga = components["schemas"]["DiaCargaOut"];
export type TotaisCarga = components["schemas"]["TotaisCargaOut"];
export type MotivoSemCarga = NonNullable<CargaAtividade["motivo"]>;
// Semana-padrão (#264, ADR 0011): GET e PUT /atletas/{id}/semana-padrao. `atividades_reaplicadas` conta as atividades que mudaram de tipo (#265).
export type SemanaPadrao = components["schemas"]["SemanaPadraoOut"];
export type SemanaPadraoVigente = components["schemas"]["VigenteOut"];
export type SemanaPadraoItem = components["schemas"]["ItemOut"];
export type SemanaPadraoVigencia = components["schemas"]["VigenciaOut"];
export type SemanaPadraoEnvio = components["schemas"]["SemanaPadraoIn"];
export type SemanaPadraoGravada = components["schemas"]["SemanaPadraoGravadaOut"];
// Tipo de treino e linha de base no GET da atividade (#266, ADR 0011): textos prontos, o app só mostra.
export type LinhaBase = NonNullable<Atividade["linha_base"]>;
export type MetricaLinhaBase = LinhaBase["metricas"][number];
export type EstadoMetricaLinhaBase = MetricaLinhaBase["estado"];
export type DivergenciaTipo = NonNullable<Atividade["tipo_divergencia"]>;
export type OrigemTipo = NonNullable<Atividade["tipo_origem"]>;
// Check-in pós-treino (#296, ADR 0012): dado de saúde; só tipos, sem função (a tela é da #299). `422` sem `input` nem `ctx`.
export type Checkin = components["schemas"]["CheckinOut"];
export type CargaPse = components["schemas"]["CargaPseOut"];
export type FeedbackTreino = components["schemas"]["FeedbackOut"]; // ADR 0013 (#328)
export type EstadoFeedback = FeedbackTreino["estado"];
// ADR 0019, adendo 25 da ADR 0004 (#755): o texto do professor e o da IA sob pedido; `FeedbackTreino` chega sempre `null`.
export type FeedbackProfessor = components["schemas"]["FeedbackProfessorOut"];
export type FeedbackIa = components["schemas"]["FeedbackIaOut"];
export type EstadoFeedbackIa = FeedbackIa["estado"];
export type PedidoFeedbackIa = components["schemas"]["PedidoFeedbackIaIn"];
export type MuitosPedidosIa = components["schemas"]["MuitosPedidosOut"];
export type CheckinEnvio = components["schemas"]["CheckinIn"];
export type CheckinsPendentes = components["schemas"]["PendentesOut"];
export type CheckinPendente = components["schemas"]["PendenteOut"];
export type AtalhoCheckin = Checkin["atalhos"][number];
export type Eixos =components["schemas"]["Eixos"];
export type ErroNaoEncontrado = components["schemas"]["Erro"];
export type ErroValidacao = components["schemas"]["HTTPValidationError"];

export type FiltroPeriodo = {
  /** AAAA-MM-DD, data local, inclusiva. */
  inicio?: string;
  /** AAAA-MM-DD, data local, inclusiva. */
  fim?: string;
};

export type OpcoesCliente = {
  /** Padrão `http://localhost:8000`. */
  baseUrl?: string;
  /** Padrão: o `fetch` global. Troque nos testes. */
  fetch?: typeof fetch;
};

export type ErroApi =
  | { tipo: "nao_encontrado"; status: 404; detalhe: ErroNaoEncontrado }
  | { tipo: "validacao"; status: 422; detalhe: ErroValidacao }
  | { tipo: "http"; status: number; /** `detail` da API (400, 413...), quando vier no corpo. */ detail?: string }
  | { tipo: "rede"; mensagem: string };

export type Resultado<T> = { ok: true; dados: T } | { ok: false; erro: ErroApi };

export const BASE_URL_PADRAO = "http://localhost:8000";

/** `GET /atletas/{atletaId}/evolucao/tiros-1km`. Nunca lança: devolve o JSON tipado ou um erro tipado. */
export async function buscarEvolucaoTiros1km(
  atletaId: number,
  filtro: FiltroPeriodo = {},
  opcoes: OpcoesCliente = {},
): Promise<Resultado<EvolucaoTiros1km>> {
  const base = (opcoes.baseUrl ?? BASE_URL_PADRAO).replace(/\/+$/, "");
  const consulta = new URLSearchParams();
  if (filtro.inicio) consulta.set("inicio", filtro.inicio);
  if (filtro.fim) consulta.set("fim", filtro.fim);
  const texto = consulta.toString();
  const url = `${base}/atletas/${encodeURIComponent(String(atletaId))}/evolucao/tiros-1km${texto ? `?${texto}` : ""}`;

  let resposta: Response;
  try {
    resposta = await (opcoes.fetch ?? fetch)(url, { headers: { Accept: "application/json" } });
  } catch (e) {
    return { ok: false, erro: { tipo: "rede", mensagem: e instanceof Error ? e.message : String(e) } };
  }

  if (resposta.ok) {
    try {
      return { ok: true, dados: (await resposta.json()) as EvolucaoTiros1km };
    } catch {
      return { ok: false, erro: { tipo: "http", status: resposta.status } };
    }
  }
  if (resposta.status === 404 || resposta.status === 422) {
    try {
      const detalhe = await resposta.json();
      return resposta.status === 404
        ? { ok: false, erro: { tipo: "nao_encontrado", status: 404, detalhe: detalhe as ErroNaoEncontrado } }
        : { ok: false, erro: { tipo: "validacao", status: 422, detalhe: detalhe as ErroValidacao } };
    } catch {
      // corpo que não é JSON: cai no erro HTTP genérico
    }
  }
  return { ok: false, erro: { tipo: "http", status: resposta.status } };
}

/** `GET /atletas/{atletaId}/atividades/{atividadeId}`: a atividade com campos prontos e o `clima`. Nunca lança. */
export async function buscarAtividade(
  atletaId: number,
  atividadeId: number,
  opcoes: OpcoesCliente = {},
): Promise<Resultado<Atividade>> {
  const base = (opcoes.baseUrl ?? BASE_URL_PADRAO).replace(/\/+$/, "");
  const url = `${base}/atletas/${encodeURIComponent(String(atletaId))}/atividades/${encodeURIComponent(String(atividadeId))}`;

  let resposta: Response;
  try {
    resposta = await (opcoes.fetch ?? fetch)(url, { headers: { Accept: "application/json" } });
  } catch (e) {
    return { ok: false, erro: { tipo: "rede", mensagem: e instanceof Error ? e.message : String(e) } };
  }
  if (resposta.ok) {
    try {
      return { ok: true, dados: (await resposta.json()) as Atividade };
    } catch {
      return { ok: false, erro: { tipo: "http", status: resposta.status } };
    }
  }
  if (resposta.status === 404 || resposta.status === 422) {
    try {
      const detalhe = await resposta.json();
      return resposta.status === 404
        ? { ok: false, erro: { tipo: "nao_encontrado", status: 404, detalhe: detalhe as ErroNaoEncontrado } }
        : { ok: false, erro: { tipo: "validacao", status: 422, detalhe: detalhe as ErroValidacao } };
    } catch {
      // corpo que não é JSON: cai no erro HTTP genérico
    }
  }
  return { ok: false, erro: { tipo: "http", status: resposta.status } };
}

/** Recorte da série de carga: por datas ou pelos últimos N dias (`ultimos`, serie_carga@2). */
export type FiltroCarga = FiltroPeriodo & {
  /** Só os últimos N dias da série. */
  ultimos?: number;
};

/** `GET /atletas/{atletaId}/carga`: série diária de CTL, ATL e TSB. `inicio`/`fim`/`ultimos` só recortam `dias`. Nunca lança. */
export async function buscarCarga(
  atletaId: number,
  filtro: FiltroCarga = {},
  opcoes: OpcoesCliente = {},
): Promise<Resultado<SerieCarga>> {
  const base = (opcoes.baseUrl ?? BASE_URL_PADRAO).replace(/\/+$/, "");
  const consulta = new URLSearchParams();
  if (filtro.inicio) consulta.set("inicio", filtro.inicio);
  if (filtro.fim) consulta.set("fim", filtro.fim);
  if (filtro.ultimos) consulta.set("ultimos", String(filtro.ultimos));
  const texto = consulta.toString();
  const url = `${base}/atletas/${encodeURIComponent(String(atletaId))}/carga${texto ? `?${texto}` : ""}`;

  let resposta: Response;
  try {
    resposta = await (opcoes.fetch ?? fetch)(url, { headers: { Accept: "application/json" } });
  } catch (e) {
    return { ok: false, erro: { tipo: "rede", mensagem: e instanceof Error ? e.message : String(e) } };
  }
  if (resposta.ok) {
    try {
      return { ok: true, dados: (await resposta.json()) as SerieCarga };
    } catch {
      return { ok: false, erro: { tipo: "http", status: resposta.status } };
    }
  }
  if (resposta.status === 404 || resposta.status === 422) {
    try {
      const detalhe = await resposta.json();
      return resposta.status === 404
        ? { ok: false, erro: { tipo: "nao_encontrado", status: 404, detalhe: detalhe as ErroNaoEncontrado } }
        : { ok: false, erro: { tipo: "validacao", status: 422, detalhe: detalhe as ErroValidacao } };
    } catch {
      // corpo que não é JSON: cai no erro HTTP genérico
    }
  }
  return { ok: false, erro: { tipo: "http", status: resposta.status } };
}

/** Arquivo para o upload: `File`/`Blob` (web) ou `{uri, name, type}` (React Native). */
export type ArquivoFit = Blob | { uri: string; name: string; type?: string };

export type SucessoUploadFit = {
  /** `true` no `201` (atividade nova); `false` no `200` (já existia). */
  criada: boolean;
  resposta: RespostaUploadFit;
};

/** `POST /atletas/{atletaId}/atividades/fit` (multipart, campo `arquivo`). Nunca lança. */
export async function enviarAtividadeFit(
  atletaId: number,
  arquivo: ArquivoFit,
  opcoes: OpcoesCliente & { nome?: string } = {},
): Promise<Resultado<SucessoUploadFit>> {
  const base = (opcoes.baseUrl ?? BASE_URL_PADRAO).replace(/\/+$/, "");
  const url = `${base}/atletas/${encodeURIComponent(String(atletaId))}/atividades/fit`;
  const form = new FormData();
  if (typeof Blob !== "undefined" && arquivo instanceof Blob) {
    form.append("arquivo", arquivo, opcoes.nome ?? (arquivo as File).name ?? "atividade.fit");
  } else {
    // React Native aceita {uri, name, type} no FormData.
    form.append("arquivo", arquivo as unknown as Blob);
  }

  let resposta: Response;
  try {
    resposta = await (opcoes.fetch ?? fetch)(url, { method: "POST", body: form, headers: { Accept: "application/json" } });
  } catch (e) {
    return { ok: false, erro: { tipo: "rede", mensagem: e instanceof Error ? e.message : String(e) } };
  }

  let corpo: unknown;
  try {
    corpo = await resposta.json();
  } catch {
    corpo = undefined;
  }
  if (resposta.status === 200 || resposta.status === 201) {
    if (corpo === undefined) return { ok: false, erro: { tipo: "http", status: resposta.status } };
    return { ok: true, dados: { criada: resposta.status === 201, resposta: corpo as RespostaUploadFit } };
  }
  if (resposta.status === 422 && corpo !== undefined) {
    return { ok: false, erro: { tipo: "validacao", status: 422, detalhe: corpo as ErroValidacao } };
  }
  if (resposta.status === 404 && corpo !== undefined) {
    return { ok: false, erro: { tipo: "nao_encontrado", status: 404, detalhe: corpo as ErroNaoEncontrado } };
  }
  const detail = (corpo as { detail?: unknown } | undefined)?.detail;
  return {
    ok: false,
    erro: typeof detail === "string" ? { tipo: "http", status: resposta.status, detail } : { tipo: "http", status: resposta.status },
  };
}

async function lerJson<T>(url: string, opcoes: OpcoesCliente): Promise<Resultado<T>> {
  let resposta: Response;
  try {
    resposta = await (opcoes.fetch ?? fetch)(url, { headers: { Accept: "application/json" } });
  } catch (e) {
    return { ok: false, erro: { tipo: "rede", mensagem: e instanceof Error ? e.message : String(e) } };
  }
  if (resposta.ok) {
    try {
      return { ok: true, dados: (await resposta.json()) as T };
    } catch {
      return { ok: false, erro: { tipo: "http", status: resposta.status } };
    }
  }
  if (resposta.status === 404 || resposta.status === 422) {
    try {
      const detalhe = await resposta.json();
      return resposta.status === 404
        ? { ok: false, erro: { tipo: "nao_encontrado", status: 404, detalhe: detalhe as ErroNaoEncontrado } }
        : { ok: false, erro: { tipo: "validacao", status: 422, detalhe: detalhe as ErroValidacao } };
    } catch {
      // corpo que não é JSON: cai no erro HTTP genérico
    }
  }
  return { ok: false, erro: { tipo: "http", status: resposta.status } };
}

const raiz = (opcoes: OpcoesCliente, atletaId: number) =>
  `${(opcoes.baseUrl ?? BASE_URL_PADRAO).replace(/\/+$/, "")}/atletas/${encodeURIComponent(String(atletaId))}`;

/** `GET /atletas/{atletaId}/evolucao/series`: o catálogo de séries da Evolução (ADR 0004, adendo 15). Nunca lança. */
export function buscarCatalogoSeries(atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<CatalogoSeries>> {
  return lerJson<CatalogoSeries>(`${raiz(opcoes, atletaId)}/evolucao/series`, opcoes);
}

/** `GET /atletas/{atletaId}/evolucao/series/{serieId}?periodo=`: pontos, faixa do normal, eixo e frase prontos. Nunca lança. */
export function buscarSerieEvolucao(
  atletaId: number,
  serieId: string,
  periodo: PeriodoSerie = "12s",
  opcoes: OpcoesCliente = {},
): Promise<Resultado<SerieEvolucao>> {
  return lerJson<SerieEvolucao>(
    `${raiz(opcoes, atletaId)}/evolucao/series/${encodeURIComponent(serieId)}?periodo=${encodeURIComponent(periodo)}`,
    opcoes,
  );
}

/** `GET /atletas/{atletaId}/inicio/cartoes`: até 5 cartões do início, com texto pronto e destino. Nunca lança. */
export function buscarCartoesInicio(atletaId: number, opcoes: OpcoesCliente = {}): Promise<Resultado<CartoesInicio>> {
  return lerJson<CartoesInicio>(`${raiz(opcoes, atletaId)}/inicio/cartoes`, opcoes);
}
