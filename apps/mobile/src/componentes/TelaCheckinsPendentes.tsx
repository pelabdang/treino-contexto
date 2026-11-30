// Lista "Sem check-in" (#299 e #727, spec docs/design/telas/checkin.md): todos os treinos sem check-in, do mais recente ao mais antigo, paginados pela API
// ("Mostrar mais"). Só o treino aparece: nada do check-in. O app não calcula janela nem prazo.
import { MaterialIcons } from "@expo/vector-icons";
import type { ErroApi } from "@treino/api-client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { buscarSemCheckin, type PendentesPagina, type PendenteSemPrazo } from "../checkin/api";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";
import { EsqueletoPendentes } from "./Esqueleto";
import { dataCurta } from "./dataCurta";
import { MODALIDADES } from "./modalidades";

type Props = {
  apiUrl: string;
  atletaId: number;
  /** Abre o check-in do treino (a rota leva só o id). */
  aoAbrirCheckin: (atividadeId: number) => void;
  aoVoltar?: () => void;
  /** Muda quando a tela volta ao foco: busca a lista de novo, sem apagar o que já está na tela. */
  atualizar?: number;
  fetchFn?: typeof fetch;
};

type Estado = { tipo: "carregando" } | { tipo: "ok"; itens: PendenteSemPrazo[]; total: number; proximo: string | null } | { tipo: "erro"; erro: ErroApi };
const PAGINA = 50;

export function TelaCheckinsPendentes({ apiUrl, atletaId, aoAbrirCheckin, aoVoltar, atualizar = 0, fetchFn }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [estado, setEstado] = useState<Estado>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  const [maisOcupado, setMaisOcupado] = useState(false);
  const [maisErro, setMaisErro] = useState(false);

  useEffect(() => {
    let ativo = true;
    buscarSemCheckin(atletaId, { limite: PAGINA }, { baseUrl: apiUrl, fetch: fetchFn }).then((r) => {
      if (!ativo) return;
      // Um erro numa atualização em segundo plano não apaga a lista que já está na tela.
      setEstado((atual) => (r.ok ? daPagina(r.dados) : atual.tipo === "ok" ? atual : { tipo: "erro", erro: r.erro }));
    });
    return () => {
      ativo = false;
    };
  }, [apiUrl, atletaId, fetchFn, tentativa, atualizar]);

  const mostrarMais = useCallback(async () => {
    if (estado.tipo !== "ok" || !estado.proximo || maisOcupado) return;
    setMaisOcupado(true);
    setMaisErro(false);
    const r = await buscarSemCheckin(atletaId, { limite: PAGINA, antesDe: estado.proximo }, { baseUrl: apiUrl, fetch: fetchFn });
    setMaisOcupado(false);
    if (!r.ok) return setMaisErro(true);
    setEstado((atual) => (atual.tipo === "ok" ? { tipo: "ok", itens: [...atual.itens, ...r.dados.pendentes], total: r.dados.total, proximo: r.dados.proximo ?? null } : atual));
  }, [estado, maisOcupado, atletaId, apiUrl, fetchFn]);

  const tentarDeNovo = useCallback(() => {
    setEstado({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  }, []);

  return (
    <ScrollView testID="rolagem-tela" contentContainerStyle={styles.container}>
      {aoVoltar && (
        <Pressable accessibilityRole="button" accessibilityLabel="Voltar" onPress={aoVoltar} style={styles.voltar}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>Voltar</Text>
        </Pressable>
      )}
      <Text accessibilityRole="header" style={styles.titulo}>
        Sem check-in
      </Text>
      <Text style={styles.texto}>Treinos que ainda não têm check-in</Text>

      {estado.tipo === "carregando" && (
        <View>
          <Text accessibilityLiveRegion="polite" style={[styles.texto, { marginTop: espaco[2] }]}>
            Carregando seus treinos...
          </Text>
          <EsqueletoPendentes />
        </View>
      )}

      {estado.tipo === "erro" && (
        <View testID="estado-erro" style={styles.estado}>
          <MaterialIcons
            name={estado.erro.tipo === "rede" ? "wifi-off" : "error-outline"}
            size={tamanho.iconeEstado}
            color={tema.cor.erro}
            accessible={false}
          />
          <Text accessibilityRole="alert" style={styles.erro}>
            {estado.erro.tipo === "rede"
              ? "Não foi possível falar com o servidor"
              : "Não foi possível carregar os pendentes. Tente de novo mais tarde."}
          </Text>
          {estado.erro.tipo === "rede" && (
            <Pressable accessibilityRole="button" onPress={tentarDeNovo} style={styles.botao}>
              <Text style={styles.botaoTexto}>Tentar de novo</Text>
            </Pressable>
          )}
        </View>
      )}

      {estado.tipo === "ok" && estado.itens.length === 0 && (
        <View testID="estado-vazio" style={styles.estado}>
          <MaterialIcons name="check-circle-outline" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
          <Text accessibilityRole="header" style={styles.estadoTitulo}>
            Nenhum treino sem check-in
          </Text>
          <Text style={styles.textoCentro}>Você fez o check-in de todos os seus treinos.</Text>
        </View>
      )}

      {estado.tipo === "ok" && estado.itens.length > 0 && (
        <View>
          <View testID="lista-pendentes" style={styles.cartao}>
            {estado.itens.map((p, i) => {
              const mod = MODALIDADES[p.modalidade];
              const quando = `${dataCurta(p.data_local)} às ${p.hora_local}`;
              return (
                <Pressable
                  key={p.atividade_id}
                  testID={`pendente-${p.atividade_id}`}
                  accessibilityRole="button"
                  accessibilityLabel={`${p.titulo}, ${quando}`}
                  onPress={() => aoAbrirCheckin(p.atividade_id)}
                  style={[styles.linha, i > 0 && styles.linhaDivisor]}
                >
                  {mod && <MaterialIcons name={mod.icone} size={tamanho.iconeGrande} color={tema.cor[mod.cor]} accessible={false} />}
                  <View style={styles.linhaTextos}>
                    <Text style={styles.linhaTitulo}>{p.titulo}</Text>
                    <Text style={styles.texto}>{quando}</Text>
                  </View>
                  <MaterialIcons name="chevron-right" size={tamanho.iconeGrande} color={tema.cor["texto-2"]} accessible={false} />
                </Pressable>
              );
            })}
          </View>
          {maisErro && (
            <Text accessibilityRole="alert" testID="mais-erro" style={styles.erro}>
              Não foi possível carregar mais. Tente de novo.
            </Text>
          )}
          {estado.proximo && (
            <Pressable testID="mostrar-mais" accessibilityRole="button" onPress={mostrarMais} style={styles.botao}>
              <Text style={styles.botaoTexto}>{maisOcupado ? "Carregando..." : "Mostrar mais"}</Text>
            </Pressable>
          )}
          <Text testID="total-pendentes" style={styles.legenda}>
            {estado.total === 1 ? "1 treino sem check-in" : `${estado.total} treinos sem check-in`}
          </Text>
        </View>
      )}
    </ScrollView>
  );
}

const daPagina = (d: PendentesPagina): Estado => ({ tipo: "ok", itens: d.pendentes, total: d.total, proximo: d.proximo ?? null });

function criarEstilos({ cor }: Tema, margem: number = espaco[4]) {
  return StyleSheet.create({
    container: {
      padding: margem,
      backgroundColor: cor.fundo,
      flexGrow: 1,
      width: "100%",
      maxWidth: larguraConteudoMax + 2 * margem,
      alignSelf: "center",
    },
    voltar: { flexDirection: "row", alignItems: "center", gap: espaco[2], minHeight: tamanho.alvoMinimo, alignSelf: "flex-start" },
    voltarTexto: { ...fonte.botao, color: cor.link },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    textoCentro: { ...fonte.corpo, color: cor["texto-2"], textAlign: "center" },
    legenda: { ...fonte.legenda, color: cor["texto-2"], marginTop: espaco[2] },
    estado: { alignItems: "center", paddingVertical: espaco[7], gap: espaco[2] },
    estadoTitulo: { ...fonte["titulo-secao"], color: cor.texto },
    erro: { ...fonte.corpo, color: cor.erro, textAlign: "center", marginBottom: espaco[3] },
    botao: {
      minHeight: tamanho.botaoAltura,
      justifyContent: "center",
      paddingHorizontal: espaco[4],
      borderRadius: raio.botao,
      backgroundColor: cor.botao,
    },
    botaoTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    cartao: {
      marginTop: espaco[3],
      borderRadius: raio.cartao,
      borderWidth: borda.fina,
      borderColor: cor.borda,
      backgroundColor: cor.superficie,
    },
    linha: { minHeight: 72, flexDirection: "row", alignItems: "center", gap: espaco[3], paddingHorizontal: espaco[4] },
    linhaDivisor: { borderTopWidth: borda.fina, borderTopColor: cor.borda },
    linhaTextos: { flex: 1 },
    linhaTitulo: { ...fonte["corpo-forte"], color: cor.texto },
  });
}
