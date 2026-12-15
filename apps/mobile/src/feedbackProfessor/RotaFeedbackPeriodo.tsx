// Liga a `TelaFeedbackPeriodo` à sessão e à navegação (semana e quinzena, #773).
import { router, Stack } from "expo-router";
import { useState } from "react";

import { TelaFeedbackPeriodo } from "../componentes/TelaFeedbackPeriodo";
import { nomeDoAluno } from "../conexoes/passagem";
import { useProfessor } from "../sessao/SessaoProvider";
import { deixarAvisoDeFeedback } from "./aviso";
import type { EscopoPeriodo } from "./periodo";

export function RotaFeedbackPeriodo({ atletaId, escopo }: { atletaId: number; escopo: EscopoPeriodo }) {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const [pendente, setPendente] = useState(false);
  const voltar = () => (router.canGoBack() ? router.back() : router.replace(`/alunos/${atletaId}`));
  return (
    <>
      {/* Com texto não enviado, o gesto de voltar do iOS fica desligado: a saída passa pelo diálogo. */}
      <Stack.Screen options={{ gestureEnabled: !pendente }} />
      <TelaFeedbackPeriodo
        apiUrl={apiUrl}
        professorId={professorId}
        atletaId={atletaId}
        escopo={escopo}
        nomeConhecido={nomeDoAluno(atletaId)}
        fetchFn={fetchFn}
        aoVoltar={voltar}
        aoConcluir={(aviso) => {
          deixarAvisoDeFeedback(aviso);
          voltar();
        }}
        aoIrParaAlunos={() => router.replace("/alunos")}
        aoMudarPendencia={setPendente}
      />
    </>
  );
}
