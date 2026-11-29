import { router } from "expo-router";

import { TelaAlunos } from "../../../componentes/TelaAlunos";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { useProfessor } from "../../../sessao/SessaoProvider";

// Só o professor (a guarda manda o atleta para o início dele). "Convidar" abre a tela de gerar o código (#667); a ficha do aluno é da Meta 16.
export default function Alunos() {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const atualizar = useContadorDeFoco();
  return <TelaAlunos apiUrl={apiUrl} professorId={professorId} fetchFn={fetchFn} atualizar={atualizar} aoConvidar={() => router.push("/alunos/convidar")} />;
}
