import { router } from "expo-router";
import { useState } from "react";

import { TelaConexoes } from "../../../componentes/TelaConexoes";
import { limparConsulta, tirarAviso } from "../../../conexoes/passagem";

export default function Conexoes() {
  // O aviso "Você está conectado a ..." é lido uma vez e fica até sair da tela.
  const [aviso] = useState(() => {
    limparConsulta();
    return tirarAviso();
  });
  return <TelaConexoes aviso={aviso} aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/conta"))} aoTerCodigo={() => router.push("/conexoes/codigo")} />;
}
