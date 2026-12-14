// API falsa do feedback escrito pelo professor (#758, ADR 0019), só com dado SINTÉTICO. CommonJS para o Jest conferir o tamanho das frases prontas.
// Só treino (a API real só aceita `escopo: "treino"`; semana e quinzena: branch rafa/773-semana-quinzena-rascunho). Contrato do PR #771: `feedback_professor` é LISTA com 0 ou 1 item. GET, PUT e DELETE `/professores/{id}/alunos/{atleta_id}/feedbacks` e POST `.../feedbacks/rascunho`. Tudo em memória.
// Alunos: 101 tudo (treino 111 já tem feedback enviado; 107 e 111 têm o da IA); 102 sem exemplos e sem treinos no período; 103 conexão desfeita;
// 104 rascunho dá 429 (espere_texto no tamanho máximo). Treinos: 112 rascunho recusado, 113 o PUT dá 500.
const AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes.";
const SEM_EXEMPLOS = "Você ainda não tem feedbacks enviados; o rascunho vem sem o seu estilo.";
const ESPERE_TEXTO_MAXIMO = "Tente de novo em 59 minutos e 59 segundo";
const RASCUNHO = "Treino de exemplo concluído no ritmo previsto.\nTexto sintético de rascunho para revisar.";
const TEXTO_IA = "Texto de exemplo gerado pela IA.\nSegunda linha do texto de exemplo.";
const LIMITES = { treino: 700 };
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
  if (m[3] && req.method === "POST") {
    lerJson(req).then((c) => {
      if (aluno === 104) return falar(429, { detail: "muitos rascunhos", espere_s: 3599, espere_texto: ESPERE_TEXTO_MAXIMO });
      if (c?.atividade_id === 112) return falar(200, { texto: null, mensagem: "Não foi possível gerar o rascunho agora. Escreva o seu texto.", motivo: "texto_reprovado", sem_exemplos_texto: null });
      return falar(200, { texto: RASCUNHO, mensagem: null, motivo: null, sem_exemplos_texto: aluno === 102 ? SEM_EXEMPLOS : null });
    });
  } else if (req.method === "GET" && LIMITES[escopo]) {
    falar(200, dadosDaTela(prof, aluno, meu.nome, escopo, atividadeId));
  } else if (req.method === "PUT") {
    lerJson(req).then((c) => {
      const limite = LIMITES[c?.escopo];
      const texto = typeof c?.texto === "string" ? c.texto.trim() : "";
      if (!limite || !texto || Array.from(texto).length > limite) return falar(422, { detail: [{ loc: ["body", "texto"], msg: "texto inválido", type: "value_error" }] });
      if (c.atividade_id === 113) return falar(500, { detail: "erro sintético" });
      const alvo = c.atividade_id;
      const editado = !!meuFeedback(prof, aluno, c.escopo, alvo);
      const gravado = { texto, enviado_texto: JA_ENVIADO.enviado_texto, editado_texto: editado ? "editado em 26/11" : null };
      enviados.set(chaveDe(prof, aluno, c.escopo, alvo), gravado);
      return falar(200, gravado);
    });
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
  FRASES: { AVISO_NOMES, SEM_EXEMPLOS, ESPERE_TEXTO_MAXIMO, JA_ENVIADO },
};
