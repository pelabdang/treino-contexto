// Resumos semanal e quinzenal do atleta (#774, spec feedback-professor.md, ADR 0019 item 6, adendo 25 da ADR 0004): a lista (Conta, Resumos) e um resumo,
// com o mesmo cartão de dois blocos do treino (professor em cima; "Gerar feedback da IA" embaixo; selo "Da IA"). Os textos de período vêm prontos da API.
// O "visto" grava a abertura (o cartão do Início some). Exceção: aberto pelo botão do cartão, ele só sai depois que o `POST` responde `200` ou `429`.
import { MaterialIcons } from "@expo/vector-icons";
import type { ErroApi, Resultado } from "@treino/api-client";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { gerarFeedbackIa, professoresDe, textoDaIa, type ResultadoIa } from "../feedbackAluno/api";
import { buscarResumoDoPeriodo, buscarResumos, marcarResumoVisto, TITULO_RESUMO, type Escopo, type Resumo, type Resumos } from "../resumos/api";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";
import { CartaoFeedbackAluno } from "./CartaoFeedbackAluno";
import { EsqueletoPendentes } from "./Esqueleto";

export const TEXTO_SEM_RESUMOS = "Os resumos aparecem aqui quando seu professor escrever ou quando você pedir um à IA.";
export const TEXTO_RESUMO_AUSENTE = "Este resumo não está mais disponível.";
export const TEXTO_CONVITE_RESUMO = "Peça um resumo da IA.";
export const TEXTO_SEM_INTERNET = "Sem conexão com a internet. Confira o sinal e tente de novo.";
export const TEXTO_NAO_CARREGOU = "Não foi possível carregar.";

type Conexao = { apiUrl: string; atletaId: number; fetchFn?: typeof fetch };
type Estado<T> = { tipo: "carregando" } | { tipo: "ok"; dados: T } | { tipo: "erro"; erro: ErroApi };

function useCarga<T>(buscar: () => Promise<Resultado<T>>, chave: string, atualizar: number) {
  const [estado, setEstado] = useState<Estado<T>>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  useEffect(() => {
    let vivo = true;
    buscar().then((r) => {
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
  const [estado, tentarDeNovo] = useCarga<Resumos>(() => buscarResumos(atletaId, { baseUrl: apiUrl, fetch: fetchFn }), `${apiUrl}-${atletaId}`, atualizar);
  return (
    <Moldura testID="tela-resumos" titulo="Resumos" aoVoltar={aoVoltar} styles={styles} tema={tema}>
      <Situacao estado={estado} tentarDeNovo={tentarDeNovo} styles={styles} tema={tema} />
      {estado.tipo === "ok" &&
        (estado.dados.itens.length === 0 ? (
          <Text testID="sem-resumos" style={styles.texto}>
            {TEXTO_SEM_RESUMOS}
          </Text>
        ) : (
          <View accessibilityRole="list" style={styles.lista}>
            {estado.dados.itens.map((r, i, todos) => (
              <Pressable
                key={`${r.escopo}-${r.periodo_inicio}`}
                testID={`resumo-${r.escopo}-${r.periodo_inicio}`}
                accessibilityRole="button"
                accessibilityLabel={`${r.periodo_texto}${r.do_professor ? ", do professor" : ""}`}
                onPress={() => aoAbrir(r.escopo, r.periodo_inicio)}
                style={comFoco([styles.linha, i < todos.length - 1 && styles.linhaDivisoria], styles.foco)}
              >
                <View style={styles.linhaColuna}>
                  <Text style={styles.linhaTexto}>{r.periodo_texto}</Text>
                  {r.do_professor ? <Text style={styles.rotulo}>Do professor</Text> : null}
                </View>
                <MaterialIcons name="chevron-right" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
              </Pressable>
            ))}
          </View>
        ))}
    </Moldura>
  );
}

export function TelaResumo({ apiUrl, atletaId, fetchFn, escopo, periodoInicio, gerarAoAbrir = false, aoVoltar }: Conexao & {
  escopo: Escopo;
  periodoInicio: string;
  /** Aberto pelo botão "Gerar feedback da IA" do cartão do Início: o pedido sai ao abrir e o "visto" espera a resposta. */
  gerarAoAbrir?: boolean;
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
  const dados = estado.tipo === "ok" ? estado.dados : null;
  // O pedido sai ao abrir só se o botão vai estar na tela: com `feedback_ia` nulo (sem treino) ou já em dia, é uma abertura comum.
  const vaiPedir = gerarAoAbrir && !!dados?.feedback_ia && !textoDaIa(dados.feedback_ia);
  const visto = useRef(false);
  const gravarVisto = useCallback(() => {
    if (visto.current) return;
    visto.current = true;
    // Falha em silêncio: o resumo continua legível e o cartão do Início volta a oferecê-lo.
    void marcarResumoVisto(atletaId, escopo, periodoInicio, opcoes).then((r) => {
      if (!r.ok) visto.current = false;
    });
  }, [atletaId, escopo, periodoInicio, opcoes]);
  useEffect(() => {
    if (dados && !vaiPedir) gravarVisto();
  }, [dados, vaiPedir, gravarVisto]);

  const gerar = useCallback(async (): Promise<ResultadoIa> => {
    const r = await gerarFeedbackIa(atletaId, { escopo, periodo_inicio: periodoInicio }, opcoes);
    // Exceção do adendo 25: só `200` e `429` contam como pedido que chegou; sem internet ou `500`, o cartão continua no Início.
    if (gerarAoAbrir && (r.ok || r.erro.tipo === "limite")) gravarVisto();
    return r;
  }, [atletaId, escopo, periodoInicio, opcoes, gerarAoAbrir, gravarVisto]);

  const ausente = estado.tipo === "erro" && estado.erro.tipo === "nao_encontrado";
  return (
    <Moldura testID="tela-resumo" titulo={TITULO_RESUMO[escopo]} aoVoltar={aoVoltar} styles={styles} tema={tema}>
      {ausente ? (
        <Text testID="resumo-ausente" style={styles.texto}>
          {TEXTO_RESUMO_AUSENTE}
        </Text>
      ) : (
        <Situacao estado={estado} tentarDeNovo={tentarDeNovo} styles={styles} tema={tema} />
      )}
      {dados && (
        <View style={styles.corpo}>
          <Text accessibilityRole="header" style={styles.periodo}>
            {dados.periodo_texto}
          </Text>
          {dados.sem_treinos_texto ? (
            <Text testID="sem-treinos" style={styles.texto}>
              {dados.sem_treinos_texto}
            </Text>
          ) : null}
          <CartaoFeedbackAluno
            key={`${escopo}-${periodoInicio}`}
            professores={professoresDe(dados.feedback_professor)}
            ia={dados.feedback_ia}
            convite={TEXTO_CONVITE_RESUMO}
            gerar={gerar}
            pedirAoAbrir={gerarAoAbrir}
            tituloOculto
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
      <View testID="estado-carregando">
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
        {rede ? TEXTO_SEM_INTERNET : TEXTO_NAO_CARREGOU}
      </Text>
      <Pressable testID="tentar-de-novo" accessibilityRole="button" onPress={tentarDeNovo} style={comFoco([styles.voltar, styles.centro], styles.foco)}>
        <Text style={styles.voltarTexto}>Tentar de novo</Text>
      </Pressable>
    </View>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignItems: "center", flexGrow: 1 },
    coluna: { width: "100%", maxWidth: larguraConteudoMax, gap: espaco[3] },
    corpo: { gap: espaco[2] },
    voltar: { flexDirection: "row", alignItems: "center", gap: espaco[2], minHeight: tamanho.alvoMinimo, alignSelf: "flex-start" },
    centro: { alignSelf: "center" },
    voltarTexto: { ...fonte.botao, color: cor.link },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    periodo: { ...fonte["titulo-secao"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    lista: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, overflow: "hidden" },
    linha: { minHeight: tamanho.listaLinhaAltura, flexDirection: "row", alignItems: "center", gap: espaco[3], paddingHorizontal: espaco[4], paddingVertical: espaco[2] },
    linhaDivisoria: { borderBottomWidth: borda.fina, borderBottomColor: cor.borda },
    linhaColuna: { flex: 1 },
    linhaTexto: { ...fonte.corpo, color: cor.texto },
    estado: { alignItems: "center", gap: espaco[2], paddingVertical: espaco[7] },
    erro: { ...fonte.corpo, color: cor.erro, textAlign: "center" },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: -2 },
  });
}
