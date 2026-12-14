// Liga a `TelaEscreverFeedback` à sessão e à navegação (comum às rotas de treino, semana e quinzena).
import { router, Stack } from "expo-router";
import { useState } from "react";

import { TelaEscreverFeedback } from "../componentes/TelaEscreverFeedback";
import { nomeDoAluno } from "../conexoes/passagem";
import { useProfessor } from "../sessao/SessaoProvider";
import type { AlvoFeedback } from "./api";
import { deixarAvisoDeFeedback } from "./aviso";

export function RotaEscreverFeedback({ atletaId, alvo, origem }: { atletaId: number; alvo: AlvoFeedback; origem: `/alunos/${number}` | `/alunos/${number}/treino/${number}` }) {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const [pendente, setPendente] = useState(false);
  const voltar = () => (router.canGoBack() ? router.back() : router.replace(origem));
  return (
    <>
      {/* Com texto não enviado, o gesto de voltar do iOS fica desligado: a saída passa pelo diálogo. */}
      <Stack.Screen options={{ gestureEnabled: !pendente }} />
      <TelaEscreverFeedback
        apiUrl={apiUrl}
        professorId={professorId}
        atletaId={atletaId}
        alvo={alvo}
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
