import { router } from "expo-router";

import { TelaConta } from "../../../componentes/TelaConta";
import { useConexoes } from "../../../conexoes/useConexoes";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { useSessao } from "../../../sessao/SessaoProvider";

export default function Conta() {
  const { estado, apiUrl, fetch: fetchFn, sair } = useSessao();
  const atualizar = useContadorDeFoco();
  const papel = estado.tipo === "dentro" ? estado.papel : "atleta";
  const atletaId = estado.tipo === "dentro" ? (estado.atletaId ?? 0) : 0;
  const conexoes = useConexoes(papel === "atleta" && atletaId > 0, apiUrl, atletaId, fetchFn, atualizar);
  return (
    <TelaConta
      papel={papel}
      nome={estado.tipo === "dentro" ? estado.nome : ""}
      conexoes={conexoes}
      aoAbrirSemanaPadrao={() => router.push("/semana-padrao")}
      aoAbrirConexoes={() => router.push("/conexoes")}
      aoAbrirResumos={() => router.push("/resumos")}
      aoTrocarSenha={() => router.push("/trocar-senha")}
      aoSair={sair}
      envio={{ apiUrl, atletaId, fetchFn, aoEnviar: () => router.navigate("/") }}
    />
  );
}
