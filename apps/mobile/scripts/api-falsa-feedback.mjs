// API falsa do lado do atleta da ADR 0019 (#759): contrato SUPOSTO até a #755 e a #756. Só texto sintético; estado em memória.
// Treino (atleta): 107 professor + IA por pedir; 111 professor editado + IA já pedida; 113 dois professores; 110 não elegível
// (`feedback_ia: null`); 114 o toque dá indisponível; 115 o toque dá 429; os demais só o botão.
// Resumos: atleta 1 tem quinzena nova do professor, semana editada e semana sem treino; atleta 7 só o convite da IA; atleta 2 nada; 28 dá 500.
const PROFESSOR = { texto: "Texto sintético do professor.\nSegundo parágrafo sintético.", autor_texto: "Carlos Exemplo · 25/11", enviado_em: "2025-03-25T12:00:00Z", editado_texto: null };
const OUTRO = { texto: "Texto sintético de outra professora.", autor_texto: "Marina Exemplo · 26/11", enviado_em: "2025-03-26T12:00:00Z", editado_texto: null };
const IA = { estado: "pronto", texto: "Texto sintético da IA.\nSegunda linha sintética.", origem_texto: "ia" };
const NAO_PEDIDO = { estado: "nao_pedido" };
const INDISPONIVEL = { estado: "indisponivel", mensagem: "Ainda não foi possível gerar o feedback deste treino. Tente de novo mais tarde." };

const pedidos = new Set();
const vistos = new Set();
const chave = (...partes) => partes.join(":");

export function leituraDoTreino(atleta, id) {
  const feedback_professor = id === 107 ? [PROFESSOR] : id === 111 ? [{ ...PROFESSOR, editado_texto: "editado em 27/11" }] : id === 113 ? [PROFESSOR, OUTRO] : [];
  if (id === 110) return { feedback_professor, feedback_ia: null };
  return { feedback_professor, feedback_ia: id === 111 || pedidos.has(chave(atleta, "treino", id)) ? IA : NAO_PEDIDO };
}

const PERIODOS = [
  { escopo: "quinzena", periodo_inicio: "2025-03-03", periodo_texto: "Quinzena de 03/03 a 16/03", do_professor: true, professores: [PROFESSOR], sem_treino: false },
  { escopo: "semana", periodo_inicio: "2025-03-10", periodo_texto: "Semana de 10/03 a 16/03", do_professor: true, professores: [{ ...PROFESSOR, editado_texto: "editado em 18/03" }], sem_treino: false },
  { escopo: "semana", periodo_inicio: "2025-02-24", periodo_texto: "Semana de 24/02 a 02/03", do_professor: true, professores: [PROFESSOR], sem_treino: true },
];
const periodosDe = (atleta) =>
  atleta === 2 ? [] : atleta === 7 ? [{ ...PERIODOS[1], do_professor: false, professores: [] }] : PERIODOS;
const item = ({ escopo, periodo_inicio, periodo_texto, do_professor }) => ({ escopo, periodo_inicio, periodo_texto, do_professor });

/** Trata as rotas novas; `true` se respondeu. */
export function rotasDeFeedback({ req, pathname, falar, lerJson }) {
  const ia = pathname.match(/^\/atletas\/(\d+)\/feedback-ia$/);
  if (ia && req.method === "POST") {
    const atleta = Number(ia[1]);
    lerJson(req).then((c) => {
      const alvo = c?.escopo === "treino" ? c.atividade_id : c?.periodo_inicio;
      if (alvo === 115) return falar(429, { detail: "limite", espere_s: 720, espere_texto: "Tente de novo em 12 minutos." });
      if (alvo === 114) return falar(200, INDISPONIVEL);
      pedidos.add(chave(atleta, c?.escopo, alvo));
      return falar(200, IA);
    });
    return true;
  }
  const r = pathname.match(/^\/atletas\/(\d+)\/resumos(?:\/(semana|quinzena)\/(\d{4}-\d{2}-\d{2})(\/visto)?)?$/);
  if (!r) return false;
  const atleta = Number(r[1]);
  if (atleta === 28) return falar(500, { detail: "erro sintético" }), true;
  const lista = periodosDe(atleta);
  if (!r[2]) {
    // Um cartão por vez: o mais recente, enquanto não for aberto.
    const resumo_novo = lista[0] && !vistos.has(chave(atleta, lista[0].escopo, lista[0].periodo_inicio)) ? item(lista[0]) : null;
    return falar(200, { resumo_novo, itens: lista.map(item) }), true;
  }
  const p = lista.find((x) => x.escopo === r[2] && x.periodo_inicio === r[3]);
  if (!p) return falar(404, { detail: "resumo não encontrado" }), true;
  if (r[4] && req.method === "PUT") {
    vistos.add(chave(atleta, p.escopo, p.periodo_inicio));
    return falar(204), true;
  }
  const feedback_ia = p.sem_treino ? null : pedidos.has(chave(atleta, p.escopo, p.periodo_inicio)) ? IA : NAO_PEDIDO;
  return falar(200, { ...item(p), feedback_professor: p.professores, feedback_ia }), true;
}
