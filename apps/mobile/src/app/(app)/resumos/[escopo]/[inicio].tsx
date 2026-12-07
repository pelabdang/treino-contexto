// Um resumo: `/resumos/<escopo>/<segunda-feira>`, a chave do período da ADR 0019 (a URL não leva texto nenhum).
import { Redirect, router, useLocalSearchParams } from "expo-router";

import { TelaResumo } from "../../../../componentes/TelasResumos";
import { useAtleta } from "../../../../sessao/SessaoProvider";

export default function Resumo() {
  const { escopo, inicio } = useLocalSearchParams<{ escopo: string; inicio: string }>();
  const { apiUrl, atletaId, fetchFn } = useAtleta();
  if ((escopo !== "semana" && escopo !== "quinzena") || !/^\d{4}-\d{2}-\d{2}$/.test(String(inicio))) return <Redirect href="/resumos" />;
  return (
    <TelaResumo
      apiUrl={apiUrl}
      atletaId={atletaId}
      fetchFn={fetchFn}
      escopo={escopo}
      periodoInicio={String(inicio)}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/"))}
    />
  );
}
