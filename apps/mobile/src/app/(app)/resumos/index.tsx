import { router } from "expo-router";

import { TelaResumos } from "../../../componentes/TelasResumos";
import { useContadorDeFoco } from "../../../navegacao/useContadorDeFoco";
import { useAtleta } from "../../../sessao/SessaoProvider";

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
      aoAbrir={(escopo, inicio) => router.push(`/resumos/${escopo}/${inicio}`)}
    />
  );
}
