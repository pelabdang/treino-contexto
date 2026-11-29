import { router } from "expo-router";
import { useState } from "react";

import { TelaConexoes } from "../../../componentes/TelaConexoes";
import { limparConsulta, tirarAviso } from "../../../conexoes/passagem";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { useAtleta } from "../../../sessao/SessaoProvider";

export default function Conexoes() {
  const { apiUrl, atletaId, fetchFn } = useAtleta();
  const atualizar = useContadorDeFoco();
  // O aviso "Você está conectado a ..." é lido uma vez e fica até sair da tela.
  const [aviso] = useState(() => {
    limparConsulta();
    return tirarAviso();
  });
  return (
    <TelaConexoes
      apiUrl={apiUrl}
      atletaId={atletaId}
      fetchFn={fetchFn}
      aviso={aviso}
      atualizar={atualizar}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/conta"))}
      aoTerCodigo={() => router.push("/conexoes/codigo")}
    />
  );
}
