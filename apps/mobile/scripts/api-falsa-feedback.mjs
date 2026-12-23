// API falsa do lado do atleta da ADR 0019 (#759), no formato da API real do treino (PR #771 e #772). Só texto sintético; estado em memória.
// Treino (atleta): 107 professor + IA por pedir; 111 professor editado + IA já pedida; 113 dois professores; 110 não elegível
// (`feedback_ia: null`); 114 o toque dá indisponível; 115 o toque dá 429; os demais só o botão.
// Resumos de semana e quinzena (#774): scripts/api-falsa-resumos.js; o `POST` com `escopo` de período vai para lá.
import resumos from "./api-falsa-resumos.js";

const PROFESSOR = { texto: "Texto sintético do professor.\nSegundo parágrafo sintético.", autor_texto: "Carlos Exemplo · 25/11", enviado_em: "2025-03-25T12:00:00Z", editado_texto: null };
const OUTRO = { texto: "Texto sintético de outra professora.", autor_texto: "Marina Exemplo · 26/11", enviado_em: "2025-03-26T12:00:00Z", editado_texto: null };
const IA = { estado: "pronto", texto: "Texto sintético da IA.\nSegunda linha sintética.", origem_texto: "ia" };
const NAO_PEDIDO = { estado: "nao_pedido" };
const INDISPONIVEL = { estado: "indisponivel", mensagem: "Ainda não foi possível gerar o feedback deste treino. Tente de novo mais tarde." };

const pedidos = new Set();
const chave = (...partes) => partes.join(":");

export function leituraDoTreino(atleta, id) {
  const feedback_professor = id === 107 ? [PROFESSOR] : id === 111 ? [{ ...PROFESSOR, editado_texto: "editado em 27/11" }] : id === 113 ? [PROFESSOR, OUTRO] : [];
  if (id === 110) return { feedback_professor, feedback_ia: null };
  return { feedback_professor, feedback_ia: id === 111 || pedidos.has(chave(atleta, "treino", id)) ? IA : NAO_PEDIDO };
}

/** Trata as rotas novas; `true` se respondeu. */
export function rotasDeFeedback({ req, pathname, falar, lerJson }) {
  if (resumos.rotas({ req, pathname, falar })) return true;
  const ia = pathname.match(/^\/atletas\/(\d+)\/feedback-ia$/);
  if (ia && req.method === "POST") {
    const atleta = Number(ia[1]);
    lerJson(req).then((c) => {
      if (c?.escopo === "semana" || c?.escopo === "quinzena" || c?.periodo_inicio != null) return resumos.pedido(atleta, c, falar);
      const alvo = c?.atividade_id;
      if (alvo === 115) return falar(429, { detail: "limite", espere_s: 720, espere_texto: "Tente de novo em 12 minutos." });
      if (alvo === 114) return falar(200, INDISPONIVEL);
      pedidos.add(chave(atleta, "treino", alvo));
      return falar(200, IA);
    });
    return true;
  }
  return false;
}
