// Quantas conexões ativas o atleta tem (a linha "Conexões · N" da aba Conta). Uma chamada ao abrir e a cada `atualizar`; falha vira 0 e a linha fica sem número.
import { useEffect, useMemo, useState } from "react";

import { buscarConexoes } from "./lista";

export function useConexoes(ativo: boolean, apiUrl: string, atletaId: number, fetchFn?: typeof fetch, atualizar: unknown = 0): number {
  const [n, setN] = useState(0);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);
  useEffect(() => {
    if (!ativo) return;
    let vivo = true;
    buscarConexoes(atletaId, opcoes).then((r) => {
      if (vivo) setN(r.ok ? r.dados.seu_professor.quantidade : 0);
    });
    return () => {
      vivo = false;
    };
  }, [ativo, atletaId, opcoes, atualizar]);
  return ativo ? n : 0;
}
