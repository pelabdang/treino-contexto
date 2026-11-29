import { router } from "expo-router";
import { useState } from "react";

import { TelaCodigo } from "../../../componentes/TelaCodigo";
import { guardarConsulta, limparConsulta, tirarAviso } from "../../../conexoes/passagem";
import { useSessao } from "../../../sessao/SessaoProvider";

export default function Codigo() {
  const { estado, apiUrl, fetch: fetchFn } = useSessao();
  const [aviso] = useState(() => {
    limparConsulta();
    return tirarAviso();
  });
  const papel = estado.tipo === "dentro" ? estado.papel : "atleta";
  const atletaId = estado.tipo === "dentro" ? (estado.atletaId ?? 0) : 0;
  return (
    <TelaCodigo
      papel={papel}
      apiUrl={apiUrl}
      atletaId={atletaId}
      fetchFn={fetchFn}
      aviso={aviso}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/conexoes"))}
      aoContinuar={(codigo, consulta) => {
        guardarConsulta(codigo, consulta);
        router.push("/conexoes/aceitar");
      }}
      aoVerConexoes={() => router.replace("/conexoes")}
    />
  );
}
