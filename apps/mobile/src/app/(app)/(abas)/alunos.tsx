import { router } from "expo-router";
import { useState } from "react";

import { TelaAlunos } from "../../../componentes/TelaAlunos";
import { tirarAviso } from "../../../conexoes/passagem";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { useProfessor } from "../../../sessao/SessaoProvider";

// Só o professor (a guarda manda o atleta para o início dele). Tocar no aluno abre a ficha (#708); "Convidar" abre a tela de gerar o código (#667).
export default function Alunos() {
  const { apiUrl, professorId, fetchFn } = useProfessor();
  const atualizar = useContadorDeFoco();
  // "Conexão com Ana desfeita." vem da ficha: lido uma vez e fica até sair da tela.
  const [aviso] = useState(() => {
    const a = tirarAviso();
    return a?.tipo === "desfeita" ? `Conexão com ${a.nome} desfeita.` : null;
  });
  return (
    <TelaAlunos
      apiUrl={apiUrl}
      professorId={professorId}
      fetchFn={fetchFn}
      atualizar={atualizar}
      aviso={aviso}
      aoAbrirAluno={(id) => router.push(`/alunos/${id}`)}
      aoConvidar={() => router.push("/alunos/convidar")}
    />
  );
}
