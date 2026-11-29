import { Redirect, router } from "expo-router";

import { TelaAceitar } from "../../../componentes/TelaAceitar";
import { consultaGuardada, deixarAviso } from "../../../conexoes/passagem";
import { useAtleta } from "../../../sessao/SessaoProvider";

export default function Aceitar() {
  const { apiUrl, atletaId, fetchFn } = useAtleta();
  const guardada = consultaGuardada();
  // Sem a consulta (página recarregada: o código só vive em memória), volta ao campo.
  if (!guardada) return <Redirect href="/conexoes/codigo" />;
  const sair = (destino: "/conexoes" | "/conexoes/codigo") => {
    // A consulta fica na memória até a tela do campo ou a lista abrirem: limpar aqui faria esta rota se redirecionar antes de sair.
    router.replace(destino);
  };
  return (
    <TelaAceitar
      apiUrl={apiUrl}
      atletaId={atletaId}
      fetchFn={fetchFn}
      codigo={guardada.codigo}
      consulta={guardada.consulta}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/conexoes/codigo"))}
      aoConectar={(nome) => {
        deixarAviso({ tipo: "conectado", nome });
        sair("/conexoes");
      }}
      aoVencer={() => {
        deixarAviso({ tipo: "venceu" });
        sair("/conexoes/codigo");
      }}
      aoJaConectado={(nome) => {
        deixarAviso({ tipo: "ja_conectado", nome });
        sair("/conexoes/codigo");
      }}
    />
  );
}
