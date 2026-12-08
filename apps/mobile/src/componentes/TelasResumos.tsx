// Resumos de semana e quinzena do atleta (#759, ADR 0019, item 6): a lista (Conta, Resumos) e um resumo, com o mesmo cartão de dois blocos
// do treino. Textos de período vêm prontos da API. Abrir um resumo é o que grava `resumo_visto` (o cartão do Início some).
import { MaterialIcons } from "@expo/vector-icons";
import type { ErroApi, OpcoesCliente, Resultado } from "@treino/api-client";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import {
  buscarResumoDoPeriodo,
  buscarResumos,
  gerarFeedbackIa,
  marcarResumoVisto,
  professoresDe,
  TITULO_RESUMO,
  type Escopo,
  type Resumo,
  type Resumos,
} from "../resumos/api";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";
import { CartaoFeedbackAluno } from "./CartaoFeedbackAluno";
import { EsqueletoPendentes } from "./Esqueleto";

export const TEXTO_SEM_RESUMOS = "Os resumos aparecem aqui quando seu professor escrever ou quando você pedir um à IA.";
export const TEXTO_SEM_TREINOS: Record<Escopo, string> = { semana: "Sem treinos nesta semana", quinzena: "Sem treinos nesta quinzena" };

type Conexao = { apiUrl: string; atletaId: number; fetchFn?: typeof fetch };
type Estado<T> = { tipo: "carregando" } | { tipo: "ok"; dados: T } | { tipo: "erro"; erro: ErroApi };

function useCarga<T>(buscar: (opcoes: OpcoesCliente) => Promise<Resultado<T>>, chave: string, atualizar: number) {
  const [estado, setEstado] = useState<Estado<T>>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  useEffect(() => {
    let vivo = true;
    buscar({}).then((r) => {
      // Um erro ao atualizar não apaga o que já está na tela.
      if (vivo) setEstado((atual) => (r.ok ? { tipo: "ok", dados: r.dados } : atual.tipo === "ok" ? atual : { tipo: "erro", erro: r.erro }));
    });
    return () => {
      vivo = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave, tentativa, atualizar]);
  const tentarDeNovo = () => {
    setEstado({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  };
  return [estado, tentarDeNovo] as const;
}

export function TelaResumos({ apiUrl, atletaId, fetchFn, atualizar = 0, aoVoltar, aoAbrir }: Conexao & {
  atualizar?: number;
  aoVoltar: () => void;
  aoAbrir: (escopo: Escopo, periodoInicio: string) => void;
}) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [estado, tentarDeNovo] = useCarga<Resumos>(
    () => buscarResumos(atletaId, { baseUrl: apiUrl, fetch: fetchFn }),
    `${apiUrl}-${atletaId}`,
    atualizar,
  );
  return (
    <Moldura testID="tela-resumos" titulo="Resumos" aoVoltar={aoVoltar} styles={styles} tema={tema}>
      <Situacao estado={estado} tentarDeNovo={tentarDeNovo} styles={styles} tema={tema} />
      {estado.tipo === "ok" &&
        (estado.dados.itens.length === 0 ? (
          <Text testID="sem-resumos" style={styles.texto}>
            {TEXTO_SEM_RESUMOS}
          </Text>
        ) : (
          <View style={styles.lista}>
            {estado.dados.itens.map((r) => (
              <Pressable
                key={`${r.escopo}-${r.periodo_inicio}`}
                testID={`resumo-${r.escopo}-${r.periodo_inicio}`}
                accessibilityRole="button"
                onPress={() => aoAbrir(r.escopo, r.periodo_inicio)}
                style={comFoco(styles.linha, styles.foco)}
              >
                <View style={{ flex: 1 }}>
                  <Text style={styles.linhaTexto}>{r.periodo_texto}</Text>
                  {r.do_professor ? <Text style={styles.rotulo}>Do seu professor</Text> : null}
                </View>
                <MaterialIcons name="chevron-right" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
              </Pressable>
            ))}
          </View>
        ))}
    </Moldura>
  );
}

export function TelaResumo({ apiUrl, atletaId, fetchFn, escopo, periodoInicio, aoVoltar }: Conexao & {
  escopo: Escopo;
  periodoInicio: string;
  aoVoltar: () => void;
}) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);
  const [estado, tentarDeNovo] = useCarga<Resumo>(
    () => buscarResumoDoPeriodo(atletaId, escopo, periodoInicio, opcoes),
    `${apiUrl}-${atletaId}-${escopo}-${periodoInicio}`,
    0,
  );
  const abriu = estado.tipo === "ok";
  useEffect(() => {
    // Falha em silêncio: o resumo continua legível e o cartão do Início volta a oferecê-lo.
    if (abriu) void marcarResumoVisto(atletaId, escopo, periodoInicio, opcoes);
  }, [abriu, atletaId, escopo, periodoInicio, opcoes]);

  return (
    <Moldura testID="tela-resumo" titulo={TITULO_RESUMO[escopo]} aoVoltar={aoVoltar} styles={styles} tema={tema}>
      <Situacao estado={estado} tentarDeNovo={tentarDeNovo} styles={styles} tema={tema} />
      {estado.tipo === "ok" && (
        <View>
          <Text style={styles.periodo}>{estado.dados.periodo_texto}</Text>
          {!estado.dados.feedback_ia && (
            <Text testID="sem-treinos" style={styles.texto}>
              {TEXTO_SEM_TREINOS[escopo]}
            </Text>
          )}
          <CartaoFeedbackAluno
            key={`${escopo}-${periodoInicio}`}
            professores={professoresDe(estado.dados.feedback_professor)}
            ia={estado.dados.feedback_ia}
            convite="Peça um resumo da IA."
            gerar={() => gerarFeedbackIa(atletaId, { escopo, periodo_inicio: periodoInicio }, opcoes)}
          />
        </View>
      )}
    </Moldura>
  );
}

type Estilos = ReturnType<typeof criarEstilos>;

function Moldura({ testID, titulo, aoVoltar, children, styles, tema }: { testID: string; titulo: string; aoVoltar: () => void; children: ReactNode; styles: Estilos; tema: Tema }) {
  return (
    <ScrollView testID={testID} contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel="Voltar" onPress={aoVoltar} style={comFoco(styles.voltar, styles.foco)}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>Voltar</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.titulo}>
          {titulo}
        </Text>
        {children}
      </View>
    </ScrollView>
  );
}

function Situacao<T>({ estado, tentarDeNovo, styles, tema }: { estado: Estado<T>; tentarDeNovo: () => void; styles: Estilos; tema: Tema }) {
  if (estado.tipo === "carregando") {
    return (
      <View>
        <Text accessibilityLiveRegion="polite" style={styles.texto}>
          Carregando...
        </Text>
        <EsqueletoPendentes />
      </View>
    );
  }
  if (estado.tipo !== "erro") return null;
  const rede = estado.erro.tipo === "rede";
  return (
    <View testID="estado-erro" style={styles.estado}>
      <MaterialIcons name={rede ? "wifi-off" : "error-outline"} size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
      <Text accessibilityRole="alert" style={styles.erro}>
        {rede ? "Sem conexão com a internet. Confira o sinal e tente de novo." : "Não foi possível carregar."}
      </Text>
      <Pressable testID="tentar-de-novo" accessibilityRole="button" onPress={tentarDeNovo} style={comFoco(styles.voltar, styles.foco)}>
        <Text style={styles.voltarTexto}>Tentar de novo</Text>
      </Pressable>
    </View>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignItems: "center", flexGrow: 1 },
    coluna: { width: "100%", maxWidth: larguraConteudoMax, gap: espaco[3] },
    voltar: { flexDirection: "row", alignItems: "center", gap: espaco[2], minHeight: tamanho.alvoMinimo, alignSelf: "flex-start" },
    voltarTexto: { ...fonte.botao, color: cor.link },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    periodo: { ...fonte["titulo-secao"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    lista: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, overflow: "hidden" },
    linha: { minHeight: tamanho.listaLinhaAltura, flexDirection: "row", alignItems: "center", gap: espaco[3], paddingHorizontal: espaco[4], paddingVertical: espaco[2], borderBottomWidth: borda.fina, borderBottomColor: cor.borda },
    linhaTexto: { ...fonte.corpo, color: cor.texto },
    estado: { alignItems: "center", gap: espaco[2], paddingVertical: espaco[7] },
    erro: { ...fonte.corpo, color: cor.erro, textAlign: "center" },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: -2 },
  });
}
