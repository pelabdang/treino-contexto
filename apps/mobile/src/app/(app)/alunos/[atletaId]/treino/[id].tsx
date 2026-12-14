import type { OpcoesCliente } from "@treino/api-client";
import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";

import { TelaTreino } from "../../../../../componentes/TelaTreino";
import { useAvisoDeFeedback } from "../../../../../feedbackProfessor/aviso";
import { buscarTreinoDoAluno } from "../../../../../ficha/api";
import { useContadorDeFoco } from "../../../../../navegacao/useContadorDeFoco";
import { useProfessor } from "../../../../../sessao/SessaoProvider";

// Treino do aluno, em leitura (#708): sem confirmar tipo, sem editar check-in, sem Evolução.
export default function TreinoDoAluno() {
  const { atletaId, id } = useLocalSearchParams<{ atletaId: string; id: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const atividadeId = Number(Array.isArray(id) ? id[0] : id);
  const atualizar = useContadorDeFoco();
  const aviso = useAvisoDeFeedback();
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const leitura = useCallback((opcoes: OpcoesCliente) => buscarTreinoDoAluno(professorId ?? 0, aluno, atividadeId, opcoes), [professorId, aluno, atividadeId]);
  return (
    <TelaTreino
      apiUrl={apiUrl}
      atletaId={aluno}
      atividadeId={atividadeId}
      fetchFn={fetchFn}
      atualizar={atualizar}
      leitura={leitura}
      avisoFeedback={aviso}
      aoEscreverFeedback={() => router.push(`/alunos/${aluno}/treino/${atividadeId}/feedback`)}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace(`/alunos/${aluno}`))}
    />
  );
}
