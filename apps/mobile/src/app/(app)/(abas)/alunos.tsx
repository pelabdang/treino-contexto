import { TelaAlunos } from "../../../componentes/TelaAlunos";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { useProfessor } from "../../../sessao/SessaoProvider";

// Só o professor (a guarda manda o atleta para o início dele). "Convidar aluno" é da #667; a ficha do aluno, da Meta 16.
export default function Alunos() {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const atualizar = useContadorDeFoco();
  return <TelaAlunos apiUrl={apiUrl} professorId={professorId} fetchFn={fetchFn} atualizar={atualizar} />;
}
