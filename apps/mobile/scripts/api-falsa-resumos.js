// API falsa dos resumos do atleta (#774, ADR 0019 item 6, adendo 25 da ADR 0004), só com dado SINTÉTICO. CommonJS para o Jest conferir o tamanho das frases.
// Segue o OpenAPI real (#824 e #822, cliente regerado): `GET /atletas/{id}/resumos` (`resumo_novo`, `itens[]`), `GET .../resumos/{escopo}/{periodo_inicio}`, `PUT .../visto` (204)
// e o `POST /atletas/{id}/feedback-ia` com `escopo` de período. Erros: `404` `resumo_nao_encontrado` (GET e PUT, fora da janela sem texto e sem IA em dia: período que não existe),
// `422` `alvo_invalido`, `periodo_invalido` (fora da segunda, em curso, ou fora da janela sem o texto da IA em dia) e `periodo_sem_treino`, `429` com `espere_s` e `espere_texto`
// (a `Retry-After` não é imitada). Todos com `detail` em lista `{loc, msg, type}`, sem repetir o enviado.
// Datas: hoje fixo em 14/12/2026 (última semana fechada = 07/12; `periodo_inicio` é sempre segunda-feira).
// Atletas: 11 a lista cheia com `resumo_novo` (a quinzena do professor: cartão "Ler resumo"); 12 só a semana de 07/12 sem professor, com `resumo_novo` (cartão com o
// botão da IA); 13 igual ao 12, mas o pedido dá `429`; 14 o pedido dá `indisponivel`; 15 o pedido dá `500`; 2 sem resumos; 28 a lista dá `500`; 29 derruba a conexão;
// 39 demora 6 s. Qualquer outro (o 1 inclusive): a lista cheia com `resumo_novo = null`, para os cartões do Início das outras capturas não mudarem.
// Períodos da lista cheia: ver `PERIODOS` (cada um é um estado da tela: professor editado, sem treino, IA pronta, desatualizada, indisponível, `429`, só professor).
const ESPERE_TEXTO = "Tente de novo em 12 minutos.";
const INDISPONIVEL_TEXTO = "Ainda não foi possível gerar o feedback deste período. Tente de novo mais tarde.";
const RODAPE_IA = "Gerado pela IA a partir dos seus dados. Não é uma recomendação.";
const PROFESSOR = {
  texto: "Semana consistente, com os treinos leves bem distribuídos.\nSegundo parágrafo de exemplo, do professor.",
  origem_texto: "professor",
  autor_texto: "Carlos Exemplo · 14/12",
  enviado_em: "2026-12-14T12:00:00Z",
  editado_texto: null,
};
const IA = { estado: "pronto", texto: "Texto de exemplo da IA sobre o período.\nSegunda linha de exemplo.", origem_texto: "ia", rodape_texto: RODAPE_IA, mensagem: null, motivo: null };
const NAO_PEDIDO = { estado: "nao_pedido", texto: null, origem_texto: null, rodape_texto: null, mensagem: null, motivo: null };
const DESATUALIZADO = { ...NAO_PEDIDO, estado: "desatualizado" };
const INDISPONIVEL = { ...NAO_PEDIDO, estado: "indisponivel", mensagem: INDISPONIVEL_TEXTO, motivo: "provedor_indisponivel" };

// `ia`: o que a leitura devolve antes do toque; `sem_treino`: a leitura traz `sem_treinos_texto` e `feedback_ia = null`.
const p = (escopo, periodo_inicio, periodo_texto, extra = {}) => ({ escopo, periodo_inicio, periodo_texto, professores: [], ia: NAO_PEDIDO, sem_treino: false, ...extra });
const PERIODOS = [
  p("quinzena", "2026-11-30", "Quinzena de 30/11 a 13/12", { professores: [PROFESSOR] }),
  p("semana", "2026-12-07", "Semana de 07/12 a 13/12", { professores: [{ ...PROFESSOR, texto: "Texto de exemplo do professor, editado depois de enviado.", editado_texto: "editado em 15/12" }] }),
  p("semana", "2026-11-30", "Semana de 30/11 a 06/12", { professores: [PROFESSOR] }),
  p("semana", "2026-11-23", "Semana de 23/11 a 29/11", { professores: [PROFESSOR], sem_treino: true }),
  p("semana", "2026-11-16", "Semana de 16/11 a 22/11", { ia: IA }),
  p("semana", "2026-11-09", "Semana de 09/11 a 15/11", { ia: DESATUALIZADO }),
  p("semana", "2026-11-02", "Semana de 02/11 a 08/11", { pedido: "indisponivel" }),
  p("semana", "2026-10-26", "Semana de 26/10 a 01/11", { pedido: "limite" }),
  p("quinzena", "2025-12-29", "Quinzena de 29/12/25 a 11/01/26", { professores: [PROFESSOR], ia: null, fora: true }), // fora da janela: só o professor, sem botão; o pedido dá `periodo_invalido`
  p("semana", "2025-11-17", "Semana de 17/11/25 a 23/11/25", { ia: IA, fora: true }), // fora da janela com o texto da IA em dia: a leitura é `200` e o pedido devolve o guardado
];
const SEMANA_DO_CARTAO = p("semana", "2026-12-07", "Semana de 07/12 a 13/12");
const COM_CARTAO = [11, 12, 13, 14, 15];
const POR_ATLETA = { 12: [SEMANA_DO_CARTAO], 13: [SEMANA_DO_CARTAO], 14: [SEMANA_DO_CARTAO], 15: [SEMANA_DO_CARTAO], 2: [] };
const periodosDe = (atleta) => POR_ATLETA[atleta] ?? PERIODOS;
// O pedido que o atleta faz no cartão ou na tela: o resultado por atleta (o cartão com o botão) ou por período (a lista cheia).
const PEDIDO_DO_ATLETA = { 13: "limite", 14: "indisponivel", 15: "erro" };

const item = (x) => ({ escopo: x.escopo, periodo_inicio: x.periodo_inicio, periodo_texto: x.periodo_texto, do_professor: x.professores.length > 0 });
const chave = (...partes) => partes.join(":");
const pedidos = new Set();
const vistos = new Set();
const sorvido = (atleta, x) => vistos.has(chave(atleta, x.escopo, x.periodo_inicio));

function leitura(atleta, x) {
  const pedido = pedidos.has(chave(atleta, x.escopo, x.periodo_inicio));
  const feedback_ia = x.sem_treino ? null : pedido ? IA : x.ia;
  return {
    ...item(x),
    sem_treinos_texto: x.sem_treino ? (x.escopo === "semana" ? "Sem treinos nesta semana." : "Sem treinos nesta quinzena.") : null,
    feedback_professor: x.professores,
    feedback_ia,
  };
}

/** `GET`, `PUT .../visto` e o resto das rotas de resumos. `true` se respondeu. */
function rotas({ req, pathname, falar }) {
  const r = pathname.match(/^\/atletas\/(\d+)\/resumos(?:\/(semana|quinzena)\/(\d{4}-\d{2}-\d{2})(\/visto)?)?$/);
  if (!r) return false;
  const atleta = Number(r[1]);
  if (atleta === 28) return falar(500, { detail: "erro sintético" }), true;
  if (atleta === 29) return req.destroy(), true;
  const responder = (status, corpo) => (atleta === 39 ? void setTimeout(() => falar(status, corpo), 6000) : falar(status, corpo));
  const lista = periodosDe(atleta);
  if (!r[2]) {
    // Um cartão por vez: o mais recente que o atleta ainda não abriu (só os atletas do cartão têm `resumo_novo`).
    const novo = COM_CARTAO.includes(atleta) ? lista.find((x) => !sorvido(atleta, x)) : null;
    return responder(200, { resumo_novo: novo ? item(novo) : null, itens: lista.map(item) }), true;
  }
  const x = lista.find((v) => v.escopo === r[2] && v.periodo_inicio === r[3]);
  if (!x) return responder(404, { detail: [{ loc: [], msg: "resumo não encontrado", type: "resumo_nao_encontrado" }] }), true;
  if (r[4]) {
    if (req.method !== "PUT") return falar(405, { detail: "método não permitido" }), true;
    vistos.add(chave(atleta, x.escopo, x.periodo_inicio));
    return falar(204), true;
  }
  return responder(200, leitura(atleta, x)), true;
}

/** `POST /atletas/{id}/feedback-ia` de período (`corpo.escopo` semana ou quinzena). */
const erro422 = (tipo, msg) => ({ detail: [{ loc: ["body"], msg, type: tipo }] });

function pedido(atleta, corpo, falar) {
  const { escopo, atividade_id, periodo_inicio } = corpo ?? {};
  // Alvo de período: `periodo_inicio` sem `atividade_id`. Incompleto ou misturado: `alvo_invalido`.
  if (!["semana", "quinzena"].includes(escopo) || atividade_id != null || typeof periodo_inicio !== "string") return falar(422, erro422("alvo_invalido", "alvo inválido"));
  const x = periodosDe(atleta).find((v) => v.escopo === escopo && v.periodo_inicio === periodo_inicio);
  // Fora da segunda, em curso ou que não existe na janela: `periodo_invalido`. Fora da janela só vale com o texto da IA em dia (então volta o guardado).
  if (!x || (x.fora && x.ia !== IA)) return falar(422, erro422("periodo_invalido", "período inválido"));
  if (x.sem_treino) return falar(422, erro422("periodo_sem_treino", "o período não tem treinos"));
  const como = PEDIDO_DO_ATLETA[atleta] ?? x.pedido;
  if (como === "limite") return falar(429, { detail: "limite de pedidos", espere_s: 720, espere_texto: ESPERE_TEXTO });
  if (como === "indisponivel") return falar(200, INDISPONIVEL);
  if (como === "erro") return falar(500, { detail: "erro sintético" });
  pedidos.add(chave(atleta, x.escopo, x.periodo_inicio));
  return falar(200, IA);
}

module.exports = { rotas, pedido, PERIODOS, SEMANA_DO_CARTAO, PROFESSOR, IA, NAO_PEDIDO, INDISPONIVEL, ESPERE_TEXTO, INDISPONIVEL_TEXTO, RODAPE_IA, leitura };
