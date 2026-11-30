// Chat do professor sobre um aluno (#709, adendo 1 da ADR 0017, spec docs/design/telas/professor-e-conexoes.md): a mesma tela do chat do atleta, com estas
// diferenças. Um aluno por conversa, fixo pela rota. O nome do aluno aparece só na tela (nunca no endereço nem no título da aba) e nunca vai a log.
// O app não calcula nem escreve respostas: o texto da resposta, da recusa (inclusive a de Evolução) e do erro vem pronto da API.
export type ContextoProfessor = {
  professorId: number;
  /** Nome do aluno, só para os títulos da tela. Vazio (página recarregada): títulos neutros. */
  nome: string;
  /** "Voltar para Alunos" na tela cheia de conexão desfeita (`404`). */
  aoAlunos: () => void;
};

export const raizDoProfessor = (professorId: number, atletaId: number) => `/professores/${encodeURIComponent(String(professorId))}/alunos/${encodeURIComponent(String(atletaId))}`;

const primeiro = (nome: string) => nome.trim().split(/\s+/)[0] || "o aluno";

/** Perguntas prontas do professor: fixas do app (a API não tem rota para elas), sem gênero ("o aluno"). O texto é enviado como pergunta comum. */
export const PERGUNTAS_PRONTAS_PROFESSOR: readonly string[] = [
  "Como foi a semana do aluno?",
  "Quais treinos do aluno estiveram fora do normal?",
  "O aluno respondeu os check-ins?",
];

export const textosDoProfessor = (nome: string) => ({
  titulo: nome ? `Sobre ${nome}` : "Sobre o aluno",
  aviso: `Só você vê esta conversa. ${nome ? primeiro(nome) : "O aluno"} não vê o que você pergunta.`,
  tituloComeco: nome ? `O que você quer saber sobre os treinos de ${primeiro(nome)}?` : "O que você quer saber sobre os treinos do aluno?",
  semTreinos: `${nome ? primeiro(nome) : "O aluno"} ainda não tem treinos aqui.`,
  rotuloIa: "Resposta de IA com números do histórico do aluno",
  desfeita: "Esta conexão foi desfeita.",
  rodapeLista: `As conversas ficam guardadas até você apagar. ${nome ? primeiro(nome) : "O aluno"} não as vê. Se a conexão for desfeita, elas são apagadas.`,
});
