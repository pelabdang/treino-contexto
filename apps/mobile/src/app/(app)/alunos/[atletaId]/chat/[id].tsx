import { router, useLocalSearchParams } from "expo-router";

import { TelaChat } from "../../../../../componentes/TelaChat";
import { nomeDoAluno } from "../../../../../conexoes/passagem";
import { useProfessor } from "../../../../../sessao/SessaoProvider";

// Conversa existente do professor sobre o aluno (#709): `/alunos/<id>/chat/<conversa>`.
export default function ChatDoAlunoConversa() {
  const { atletaId, id } = useLocalSearchParams<{ atletaId: string; id: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const conversaId = Number(Array.isArray(id) ? id[0] : id);
  const { apiUrl, professorId, fetchFn } = useProfessor();
  return (
    <TelaChat
      key={conversaId}
      apiUrl={apiUrl}
      atletaId={aluno}
      fetchFn={fetchFn}
      conversaId={conversaId}
      professor={{ professorId: professorId ?? 0, nome: nomeDoAluno(aluno), aoAlunos: () => router.replace("/alunos") }}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace(`/alunos/${aluno}`))}
      aoEsperarNoInicio={() => router.replace(`/alunos/${aluno}`)}
      aoAbrirConversas={() => router.push(`/alunos/${aluno}/chat/conversas`)}
      aoAbrirTreino={(treino) => router.push(`/alunos/${aluno}/treino/${treino}`)}
      aoAbrirEvolucao={() => {}}
    />
  );
}
