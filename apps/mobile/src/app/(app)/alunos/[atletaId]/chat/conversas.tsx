import { router, useLocalSearchParams } from "expo-router";

import { TelaConversas } from "../../../../../componentes/TelaConversas";
import { nomeDoAluno } from "../../../../../conexoes/passagem";
import { useContadorDeFoco } from "../../../../../navegacao/useContadorDeFoco";
import { useProfessor } from "../../../../../sessao/SessaoProvider";

// Conversas do professor sobre o aluno (#709): `/alunos/<id>/chat/conversas`.
export default function ConversasDoAluno() {
  const { atletaId } = useLocalSearchParams<{ atletaId: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const atualizar = useContadorDeFoco();
  const { apiUrl, professorId, fetchFn } = useProfessor();
  return (
    <TelaConversas
      apiUrl={apiUrl}
      atletaId={aluno}
      fetchFn={fetchFn}
      atualizar={atualizar}
      professor={{ professorId: professorId ?? 0, nome: nomeDoAluno(aluno), aoAlunos: () => router.replace("/alunos") }}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace(`/alunos/${aluno}/chat`))}
      aoAbrirConversa={(id) => router.push(`/alunos/${aluno}/chat/${id}`)}
      aoNovaConversa={() => router.push(`/alunos/${aluno}/chat`)}
    />
  );
}
