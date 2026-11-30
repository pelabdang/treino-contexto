import { router } from "expo-router";

import { TelaCaixaDoDia } from "../../../componentes/TelaCaixaDoDia";
import { useProfessor } from "../../../sessao/SessaoProvider";

// Caixa do dia v3 (#708): o nome do aluno abre a ficha; sem alunos conectados, "Convidar aluno".
export default function CaixaDoDia() {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  return (
    <TelaCaixaDoDia
      apiUrl={apiUrl}
      professorId={professorId}
      fetchFn={fetchFn}
      aoAbrirAluno={(id) => router.push(`/alunos/${id}`)}
      aoConvidar={() => router.push("/alunos/convidar")}
    />
  );
}
