import { router } from "expo-router";

import { TelaResumos } from "../../../componentes/TelasResumos";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { rotaDoResumo } from "../../../resumos/api";
import { useAtleta } from "../../../sessao/SessaoProvider";

// Conta → Resumos (#774): a lista de semana e quinzena do atleta, mais recente primeiro.
export default function Resumos() {
  const atualizar = useContadorDeFoco();
  const { apiUrl, atletaId, fetchFn } = useAtleta();
  return (
    <TelaResumos
      apiUrl={apiUrl}
      atletaId={atletaId}
      fetchFn={fetchFn}
      atualizar={atualizar}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/conta"))}
      aoAbrir={(escopo, inicio) => router.push(rotaDoResumo(escopo, inicio))}
    />
  );
}
