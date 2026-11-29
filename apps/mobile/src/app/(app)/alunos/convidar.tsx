import { router } from "expo-router";

import { TelaConvidar } from "../../../componentes/TelaConvidar";
import { useProfessor } from "../../../sessao/SessaoProvider";

// Só o professor (a guarda manda o atleta para o início dele). Quem chega aqui é a lista de Alunos (#666), pelo botão "Convidar".
export default function Convidar() {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  return (
    <TelaConvidar
      apiUrl={apiUrl}
      professorId={professorId}
      fetchFn={fetchFn}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/alunos"))}
      aoVerConvites={() => router.replace("/alunos")}
      aoSemAcesso={() => router.replace("/")}
    />
  );
}
