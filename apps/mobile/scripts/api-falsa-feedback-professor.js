// API falsa do feedback escrito pelo professor (#758, ADR 0019), só com dado SINTÉTICO. CommonJS para o Jest conferir o tamanho das frases prontas.
// Treino e período (semana e quinzena, #773, no formato do adendo 25 da ADR 0004: `periodos[]`, `periodos_enviados[]`, `resumo_periodo`). Contrato do PR #771: `feedback_professor` é LISTA com 0 ou 1 item. GET, PUT e DELETE `/professores/{id}/alunos/{atleta_id}/feedbacks` e POST `.../feedbacks/rascunho`. Tudo em memória.
// Alunos: 101 tudo (treino 111 já tem feedback enviado; 107 e 111 têm o da IA); 102 sem exemplos e sem treinos no período; 103 conexão desfeita;
// 104 rascunho dá 429 (espere_texto no tamanho máximo). Treinos: 112 rascunho recusado, 113 o PUT dá 500.
// Período (hoje fixo em 14/12/2026, para o teste não depender do relógio; último fechado = semana de 07/12; semanas `periodo_inicio` = segundas):
// 2026-12-07 padrão, com o "Da IA" do aluno 101; 2026-11-30 já enviado (dentro da janela); 2026-11-23 sem treinos (sem rascunho); 2025-11-17 (semana)
// e 2025-12-29 (quinzena, cruza o ano) já enviados e FORA da janela; 2026-10-26 rascunho recusado; 2026-10-19 o PUT dá 500; 2026-10-12 o PUT dá
// `422 periodo_invalido` (a janela andou); 2026-10-05 o rascunho dá `422 periodo_sem_treino`. Qualquer outro período fora da lista: `422 periodo_invalido`.
const AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes.";
const SEM_EXEMPLOS = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo.";
const ESPERE_TEXTO_MAXIMO = "Tente de novo em 1 hora.";
const RASCUNHO = "Treino de exemplo concluído no ritmo previsto.\nTexto sintético de rascunho para revisar.";
const TEXTO_IA = "Texto de exemplo gerado pela IA.\nSegunda linha do texto de exemplo.";
const LIMITES = { treino: 700, semana: 1000, quinzena: 1000 };
const ESCOPOS_PERIODO = ["semana", "quinzena"];
const JA_ENVIADO = { texto: "Texto de exemplo escrito pelo professor.", origem_texto: "professor", autor_texto: "Carlos Exemplo · 25/11", enviado_em: "2025-11-25T12:00:00Z", enviado_texto: "Você enviou este feedback em 25/11.", editado_texto: null };
const DESFEITA = { detail: [{ loc: [], msg: "aluno não encontrado", type: "atleta_nao_encontrado" }] };

const enviados = new Map(); // "prof:aluno:escopo:alvo" -> feedback (ou null depois de apagado)
const chaveDe = (prof, aluno, escopo, alvo) => `${prof}:${aluno}:${escopo}:${alvo}`;
const meuFeedback = (prof, aluno, escopo, alvo) => {
  const chave = chaveDe(prof, aluno, escopo, alvo);
  if (enviados.has(chave)) return enviados.get(chave);
  return aluno === 101 && escopo === "treino" && Number(alvo) === 111 ? JA_ENVIADO : null;
};
/** Como a API real: lista com o feedback do professor da sessão, ou vazia. */
const minhaLista = (prof, aluno, escopo, alvo) => {
  const f = meuFeedback(prof, aluno, escopo, alvo);
  return f ? [f] : [];
};
const daIA = (aluno, escopo, alvo) =>
  aluno === 101 && [107, 111].includes(Number(alvo)) ? { estado: "pronto", texto: TEXTO_IA, origem_texto: "ia", rodape_texto: null, mensagem: null, motivo: null } : null;

// ---- Período (#773) ----
const HOJE = Date.UTC(2026, 11, 14);
const DIA = 86400000;
const iso = (ms) => new Date(ms).toISOString().slice(0, 10);
const doIso = (d) => Date.parse(`${d}T00:00:00Z`);
/** "Semana de 08/12 a 14/12"; com alguma data fora do ano de hoje, as duas pontas levam o ano (dd/mm/aa), como manda a spec. */
function periodoTexto(escopo, inicio) {
  const ini = doIso(inicio);
  const fim = ini + (escopo === "semana" ? 7 : 14) * DIA - DIA;
  const outroAno = new Date(ini).getUTCFullYear() !== 2026 || new Date(fim).getUTCFullYear() !== 2026;
  const f = (ms) => {
    const [a, m, d] = iso(ms).split("-");
    return outroAno ? `${d}/${m}/${a.slice(2)}` : `${d}/${m}`;
  };
  return `${escopo === "semana" ? "Semana" : "Quinzena"} de ${f(ini)} a ${f(fim)}`;
}
const item = (escopo, inicio) => ({ periodo_inicio: inicio, periodo_texto: periodoTexto(escopo, inicio) });
const ULTIMO_FECHADO = "2026-12-07";
/** Os fechados das 12 semanas, do mais recente: a semana tem 12; a quinzena começa em cada uma das 11 primeiras semanas (as duas dentro da janela). */
function recentes(escopo) {
  const n = escopo === "semana" ? 12 : 11;
  const fim = escopo === "semana" ? doIso(ULTIMO_FECHADO) : doIso(ULTIMO_FECHADO) - 7 * DIA;
  return Array.from({ length: n }, (_, i) => item(escopo, iso(fim - i * 7 * DIA)));
}
const FORA_DA_JANELA = { semana: "2025-11-17", quinzena: "2025-12-29" };
const SEM_TREINOS = { semana: "2026-11-23", quinzena: "2026-11-16" };
const SEM_TREINOS_TEXTO = { semana: "Sem treinos nesta semana.", quinzena: "Sem treinos nesta quinzena." };
const FRASES_SEMANA = [
  "3 treinos, 155 min e 26,00 km.",
  "Semana 1, feito/previsto: leve 2/1, intervalado 1/1.",
  "Semana 1, carga: 210,0 pontos.",
  "Condicionamento (CTL) 30,0, fadiga (ATL) 28,0, forma (TSB) +2,0.",
  "CTL: 1,0 abaixo do domingo anterior.",
  "O aluno registrou dor em 1 treino.",
  "Sono: 7 h 3 min por noite, dentro do normal.",
  "VFC: 43 ms, 5 ms abaixo do normal de 48 ms.",
  "FC de repouso: 60 bpm, 8 bpm acima do normal de 52 bpm.",
];
// A mais longa permitida (90 caracteres), para a captura de fonte grande.
const FRASE_MAIS_LONGA = "Semana 2, feito/previsto: leve 2/2, longo 1/1, intervalado 1/1, fartlek 0/1, moderado 1/1.";
const FRASES_QUINZENA = [
  "6 treinos, 310 min e 52,00 km.",
  "Semana 1, carga: 210,0 pontos.",
  "Semana 2, carga: 190,0 pontos.",
  FRASE_MAIS_LONGA,
  "CTL: 1,0 abaixo do domingo anterior à quinzena.",
  "O aluno registrou dor em 1 treino.",
  "Sono: 6 h 15 min por noite, 1 h abaixo do normal de 7 h 15 min.",
  "VFC: 7 de 14 noites com dado nesta quinzena; sem comparação com o normal.",
];
const TEXTO_IA_PERIODO = "Texto de exemplo gerado pela IA para o período.\nSegunda linha do texto de exemplo.";
const RASCUNHO_PERIODO = "Período de exemplo concluído no ritmo previsto.\nTexto sintético de rascunho para revisar.";
const PERIODO_INVALIDO = { detail: [{ loc: ["query", "periodo_inicio"], msg: "período não aceita texto", type: "periodo_invalido" }] };
const ENVIADOS_INICIAIS = { semana: ["2026-11-30", FORA_DA_JANELA.semana], quinzena: ["2026-11-09", FORA_DA_JANELA.quinzena] };
const TEXTO_ENVIADO_PERIODO = "Texto de exemplo do professor sobre o período.";

const gravados = (prof, aluno, escopo) => {
  const inicial = aluno === 101 ? ENVIADOS_INICIAIS[escopo] : [];
  const chaves = new Set(inicial.filter((c) => enviados.get(chaveDe(prof, aluno, escopo, c)) !== null));
  for (const [k, v] of enviados) {
    const [p, a, e, c] = k.split(":");
    if (v && Number(p) === prof && Number(a) === aluno && e === escopo) chaves.add(c);
  }
  return [...chaves].sort().reverse();
};
const meuDoPeriodo = (prof, aluno, escopo, inicio) => {
  const chave = chaveDe(prof, aluno, escopo, inicio);
  if (enviados.has(chave)) return enviados.get(chave);
  return aluno === 101 && ENVIADOS_INICIAIS[escopo].includes(inicio) ? { ...JA_ENVIADO, texto: TEXTO_ENVIADO_PERIODO } : null;
};

/** `inicio` pode estar em `periodos[]`, em `periodos_enviados[]` ou não valer. */
function leituraDoPeriodo(prof, aluno, nome, escopo, pedido) {
  const lista = recentes(escopo);
  const inicio = pedido || lista[0].periodo_inicio;
  const naJanela = lista.some((p) => p.periodo_inicio === inicio);
  const meu = meuDoPeriodo(prof, aluno, escopo, inicio);
  if (!naJanela && !meu) return null;
  const semTreinos = inicio === SEM_TREINOS[escopo];
  // Como a API real (#849): fora da janela o resumo vem normalmente; só o rascunho some (`rascunho_disponivel = false`).
  const frases = semTreinos ? [] : escopo === "semana" ? FRASES_SEMANA : FRASES_QUINZENA;
  return {
    escopo,
    atividade_id: null,
    periodo_inicio: inicio,
    aluno_nome: nome,
    alvo_texto: periodoTexto(escopo, inicio),
    periodos: lista,
    periodos_enviados: gravados(prof, aluno, escopo).map((c) => item(escopo, c)),
    aviso_nomes: AVISO_NOMES,
    limite_caracteres: LIMITES[escopo],
    rascunho_disponivel: naJanela && !semTreinos,
    sem_exemplos_texto: aluno === 102 ? SEM_EXEMPLOS : null,
    resumo_periodo: semTreinos ? { frases: [], sem_treinos_texto: SEM_TREINOS_TEXTO[escopo] } : { frases, sem_treinos_texto: null },
    feedback_professor: meu ? [meu] : [],
    feedback_ia: aluno === 101 && inicio === ULTIMO_FECHADO && escopo === "semana" ? { estado: "pronto", texto: TEXTO_IA_PERIODO, origem_texto: "ia", rodape_texto: RODAPE_PROFESSOR, mensagem: null, motivo: null } : null,
  };
}
const RODAPE_PROFESSOR = "Gerado pela IA a partir dos dados do aluno. Não é uma recomendação.";

/** Os campos novos do treino visto pela ficha. */
const camposNoTreino = (prof, aluno, atividadeId) => ({ feedback_professor: minhaLista(prof, aluno, "treino", atividadeId), feedback_ia: daIA(aluno, "treino", atividadeId) });

function dadosDaTela(prof, aluno, nome, escopo, atividadeId) {
  return {
    escopo: "treino",
    atividade_id: atividadeId,
    aluno_nome: nome,
    alvo_texto: "Corrida · ter, 25/11",
    aviso_nomes: AVISO_NOMES,
    limite_caracteres: LIMITES.treino,
    rascunho_disponivel: true,
    sem_exemplos_texto: aluno === 102 ? SEM_EXEMPLOS : null,
    feedback_professor: minhaLista(prof, aluno, "treino", atividadeId),
    feedback_ia: daIA(aluno, "treino", atividadeId),
  };
}

/** Atende as rotas do feedback; devolve `false` quando o caminho é outro. */
function atender({ req, pathname, searchParams, falar, lerJson, alunosDe }) {
  const m = pathname.match(/^\/professores\/(\d+)\/alunos\/(\d+)\/feedbacks(\/rascunho)?$/);
  if (!m) return false;
  const prof = Number(m[1]);
  const aluno = Number(m[2]);
  const meu = alunosDe(prof).find((a) => a.atleta_id === aluno);
  if (!meu || aluno === 103) {
    falar(404, DESFEITA);
    return true;
  }
  const escopo = searchParams.get("escopo");
  const atividadeId = Number(searchParams.get("atividade_id"));
  const periodoInicio = searchParams.get("periodo_inicio");
  const periodo = ESCOPOS_PERIODO.includes(escopo);
  if (m[3] && req.method === "POST") {
    lerJson(req).then((c) => {
      if (aluno === 104) return falar(429, { detail: "muitos rascunhos", espere_s: 3599, espere_texto: ESPERE_TEXTO_MAXIMO });
      if (ESCOPOS_PERIODO.includes(c?.escopo)) {
        // Como a API real (#852): o rascunho só vale para período fechado e dentro das 12 semanas; sem treino, `periodo_sem_treino`.
        if (!recentes(c.escopo).some((p) => p.periodo_inicio === c.periodo_inicio)) return falar(422, PERIODO_INVALIDO);
        if (c.periodo_inicio === SEM_TREINOS[c.escopo]) return falar(422, { detail: [{ loc: ["body", "periodo_inicio"], msg: "período sem treino", type: "periodo_sem_treino" }] });
        if (c.periodo_inicio === "2026-10-05") return falar(422, { detail: [{ loc: ["body", "periodo_inicio"], msg: "período sem treino", type: "periodo_sem_treino" }] });
        if (c.periodo_inicio === "2026-10-26") return falar(200, { texto: null, mensagem: "Não foi possível gerar o rascunho agora. Escreva o seu texto.", motivo: "texto_reprovado", sem_exemplos_texto: null });
        return falar(200, { texto: RASCUNHO_PERIODO, mensagem: null, motivo: null, sem_exemplos_texto: aluno === 102 ? SEM_EXEMPLOS : null });
      }
      if (c?.atividade_id === 112) return falar(200, { texto: null, mensagem: "Não foi possível gerar o rascunho agora. Escreva o seu texto.", motivo: "texto_reprovado", sem_exemplos_texto: null });
      return falar(200, { texto: RASCUNHO, mensagem: null, motivo: null, sem_exemplos_texto: aluno === 102 ? SEM_EXEMPLOS : null });
    });
  } else if (req.method === "GET" && periodo) {
    const dados = leituraDoPeriodo(prof, aluno, meu.nome, escopo, periodoInicio);
    if (dados) falar(200, dados);
    else falar(422, PERIODO_INVALIDO);
  } else if (req.method === "GET" && LIMITES[escopo]) {
    falar(200, dadosDaTela(prof, aluno, meu.nome, escopo, atividadeId));
  } else if (req.method === "PUT") {
    lerJson(req).then((c) => {
      const limite = LIMITES[c?.escopo];
      const texto = typeof c?.texto === "string" ? c.texto.trim() : "";
      if (!limite || !texto || Array.from(texto).length > limite) return falar(422, { detail: [{ loc: ["body", "texto"], msg: "texto inválido", type: !texto ? "texto_vazio" : "texto_longo" }] });
      if (ESCOPOS_PERIODO.includes(c.escopo)) {
        // Escrever o primeiro texto só na janela; editar o que já existe não tem prazo.
        const lista = recentes(c.escopo);
        const existe = !!meuDoPeriodo(prof, aluno, c.escopo, c.periodo_inicio);
        if (c.periodo_inicio === "2026-10-12" || (!existe && !lista.some((p) => p.periodo_inicio === c.periodo_inicio))) return falar(422, PERIODO_INVALIDO);
        if (c.periodo_inicio === "2026-10-19") return falar(500, { detail: "erro sintético" });
        const gravado = { texto, origem_texto: "professor", enviado_texto: JA_ENVIADO.enviado_texto, editado_texto: existe ? "editado em 26/11" : null };
        enviados.set(chaveDe(prof, aluno, c.escopo, c.periodo_inicio), gravado);
        return falar(200, gravado);
      }
      if (c.atividade_id === 113) return falar(500, { detail: "erro sintético" });
      const alvo = c.atividade_id;
      const editado = !!meuFeedback(prof, aluno, c.escopo, alvo);
      const gravado = { texto, enviado_texto: JA_ENVIADO.enviado_texto, editado_texto: editado ? "editado em 26/11" : null };
      enviados.set(chaveDe(prof, aluno, c.escopo, alvo), gravado);
      return falar(200, gravado);
    });
  } else if (req.method === "DELETE" && periodo) {
    // Idempotente: 204 também sem texto. Depois de apagado, o período sai de `periodos_enviados[]`.
    enviados.set(chaveDe(prof, aluno, escopo, periodoInicio), null);
    falar(204);
  } else if (req.method === "DELETE" && LIMITES[escopo]) {
    enviados.set(chaveDe(prof, aluno, escopo, atividadeId), null);
    falar(204);
  } else {
    falar(404, { detail: "não encontrado" });
  }
  return true;
}

module.exports = {
  atender,
  camposNoTreino,
  dadosDaTela,
  FRASES: { AVISO_NOMES, SEM_EXEMPLOS, ESPERE_TEXTO_MAXIMO, JA_ENVIADO, SEM_TREINOS_TEXTO, FRASES_SEMANA, FRASES_QUINZENA, FRASE_MAIS_LONGA, RODAPE_PROFESSOR },
  periodoTexto,
};
