import { Redirect, useLocalSearchParams } from "expo-router";

import { RotaFeedbackPeriodo } from "../../../../../feedbackProfessor/RotaFeedbackPeriodo";

// Feedback da semana ou da quinzena (#773). Outro valor volta à ficha (o mensal está fora, ADR 0019). Só ids e o escopo no endereço.
export default function FeedbackDoPeriodo() {
  const { atletaId, periodo } = useLocalSearchParams<{ atletaId: string; periodo: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const escopo = Array.isArray(periodo) ? periodo[0] : periodo;
  if (escopo !== "semana" && escopo !== "quinzena") return <Redirect href={`/alunos/${aluno}`} />;
  return <RotaFeedbackPeriodo key={escopo} atletaId={aluno} escopo={escopo} />;
}
