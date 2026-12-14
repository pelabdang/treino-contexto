import { Redirect, useLocalSearchParams } from "expo-router";

import { RotaEscreverFeedback } from "../../../../../feedbackProfessor/RotaEscreverFeedback";

// Feedback da semana ou da quinzena (#758). Outro valor volta à ficha (o mensal está fora, ADR 0019).
export default function FeedbackDoPeriodo() {
  const { atletaId, periodo } = useLocalSearchParams<{ atletaId: string; periodo: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  if (periodo !== "semana" && periodo !== "quinzena") return <Redirect href={`/alunos/${aluno}`} />;
  return <RotaEscreverFeedback key={periodo} atletaId={aluno} alvo={{ escopo: periodo }} origem={`/alunos/${aluno}`} />;
}
