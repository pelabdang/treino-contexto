import { router, useLocalSearchParams } from "expo-router";

import { trocarEnderecoDaConversa } from "../../../../../chat/endereco";
import { TelaChat } from "../../../../../componentes/TelaChat";
import { nomeDoAluno } from "../../../../../conexoes/passagem";
import { useProfessor } from "../../../../../sessao/SessaoProvider";

// Conversa nova do professor sobre o aluno (#709): `/alunos/<id>/chat`. O id vai no endereço; o nome do aluno, nunca.
export default function ChatDoAluno() {
  const { atletaId } = useLocalSearchParams<{ atletaId: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const aoAlunos = () => router.replace("/alunos");
  return (
    <TelaChat
      apiUrl={apiUrl}
      atletaId={aluno}
      fetchFn={fetchFn}
      professor={{ professorId: professorId ?? 0, nome: nomeDoAluno(aluno), aoAlunos }}
      aoCriada={(id) => trocarEnderecoDaConversa(id, `/alunos/${aluno}/chat`)}
      aoEsperarNoInicio={() => router.replace(`/alunos/${aluno}`)}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace(`/alunos/${aluno}`))}
      aoAbrirConversas={() => router.push(`/alunos/${aluno}/chat/conversas`)}
      aoAbrirTreino={(id) => router.push(`/alunos/${aluno}/treino/${id}`)}
      aoAbrirEvolucao={() => {}}
    />
  );
}
