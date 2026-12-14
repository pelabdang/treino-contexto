import { useLocalSearchParams } from "expo-router";

import { RotaEscreverFeedback } from "../../../../../../feedbackProfessor/RotaEscreverFeedback";

// Escrever o feedback de um treino (#758): só o professor (a guarda do `(app)` cuida do papel). No endereço vão só os ids.
export default function FeedbackDoTreino() {
  const { atletaId, id } = useLocalSearchParams<{ atletaId: string; id: string }>();
  const aluno = Number(Array.isArray(atletaId) ? atletaId[0] : atletaId);
  const atividadeId = Number(Array.isArray(id) ? id[0] : id);
  return <RotaEscreverFeedback atletaId={aluno} alvo={{ escopo: "treino", atividadeId }} origem={`/alunos/${aluno}/treino/${atividadeId}`} />;
}
