import { router, useLocalSearchParams } from "expo-router";

import { TelaFicha } from "../../../../componentes/TelaFicha";
import { deixarAviso, guardarNomeDoAluno } from "../../../../conexoes/passagem";
import { useAvisoDeFeedback } from "../../../../feedbackProfessor/aviso";
import { useContadorDeFoco } from "../../../../navegacao/useContadorDeFoco";
import { useProfessor } from "../../../../sessao/SessaoProvider";

// Ficha do aluno (#708): só o professor (a guarda manda o atleta ao início dele). O id do aluno vai no endereço; o nome, nunca.
export default function Ficha() {
  const { atletaId } = useLocalSearchParams<{ atletaId: string }>();
  const id = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const atualizar = useContadorDeFoco();
  const aviso = useAvisoDeFeedback();
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const voltar = () => (router.canGoBack() ? router.back() : router.replace("/alunos"));
  return (
    <TelaFicha
      apiUrl={apiUrl}
      professorId={professorId}
      atletaId={id}
      fetchFn={fetchFn}
      atualizar={atualizar}
      aoVoltar={voltar}
      aviso={aviso}
      aoEscreverFeedback={(periodo) => router.push(`/alunos/${id}/feedback/${periodo}`)}
      aoConhecerNome={(nome) => guardarNomeDoAluno(id, nome)}
      aoPerguntar={() => router.push(`/alunos/${id}/chat`)}
      aoAbrirTreino={(atividadeId) => router.push(`/alunos/${id}/treino/${atividadeId}`)}
      aoDesfeita={(nome) => {
        deixarAviso({ tipo: "desfeita", nome });
        router.replace("/alunos");
      }}
    />
  );
}
