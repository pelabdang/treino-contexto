// Um resumo: `/resumos/<escopo>/<segunda-feira>`, a chave do período da ADR 0019 (o endereço não leva texto nenhum). `?gerar=1`: aberto pelo botão do cartão do Início.
import { Redirect, router, useLocalSearchParams } from "expo-router";

import { TelaResumo } from "../../../../componentes/TelasResumos";
import { periodoValido } from "../../../../resumos/api";
import { useAtleta } from "../../../../sessao/SessaoProvider";

export default function Resumo() {
  const { escopo, inicio, gerar } = useLocalSearchParams<{ escopo: string; inicio: string; gerar?: string }>();
  const { apiUrl, atletaId, fetchFn } = useAtleta();
  if (!periodoValido(escopo, inicio)) return <Redirect href="/resumos" />;
  return (
    <TelaResumo
      apiUrl={apiUrl}
      atletaId={atletaId}
      fetchFn={fetchFn}
      escopo={escopo}
      periodoInicio={inicio}
      gerarAoAbrir={gerar === "1"}
      aoVoltar={() => (router.canGoBack() ? router.back() : router.replace("/"))}
    />
  );
}
