// Folha "Escolher período" (#773, spec docs/design/telas/feedback-professor.md, Parte 4, seção 2). Duas seções, nesta ordem: "Já enviados"
// (`periodos_enviados[]`, de qualquer idade, sem paginação) e "Últimas 12 semanas" (`periodos[]`). A marca "Enviado" vem só do cruzamento
// de `periodo_inicio` entre as duas listas: o app não calcula nada. Celular: folha de baixo; computador: caixa centrada de 400.
import { MaterialIcons } from "@expo/vector-icons";
import { type ComponentRef, useEffect, useMemo, useRef } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from "react-native";

import type { PeriodoItem } from "../feedbackProfessor/periodo";
import { FOCAVEL, focar } from "../navegacao/foco";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, larguraMargemGrande, raio, tamanho, useTema, type Tema } from "../tema";

export const TITULO_FOLHA = "Escolher período";

type Props = {
  visivel: boolean;
  enviados: PeriodoItem[];
  recentes: PeriodoItem[];
  /** O `periodo_inicio` aberto na tela. */
  selecionado: string | null;
  aoEscolher: (periodo: PeriodoItem) => void;
  aoFechar: () => void;
};

export function FolhaPeriodo({ visivel, enviados, recentes, selecionado, aoEscolher, aoFechar }: Props) {
  const tema = useTema();
  const computador = useWindowDimensions().width >= larguraMargemGrande;
  const styles = useMemo(() => criarEstilos(tema, computador), [tema, computador]);
  const titulo = useRef<ComponentRef<typeof Text>>(null);
  useEffect(() => {
    if (!visivel) return;
    const t = setTimeout(() => focar(titulo.current), 0);
    return () => clearTimeout(t);
  }, [visivel]);
  const chavesEnviadas = useMemo(() => new Set(enviados.map((p) => p.periodo_inicio)), [enviados]);

  const linha = (p: PeriodoItem, secao: string) => {
    const marcado = p.periodo_inicio === selecionado;
    const enviado = chavesEnviadas.has(p.periodo_inicio);
    const rotulo = [p.periodo_texto, enviado ? "enviado" : null, marcado ? "selecionado" : null].filter(Boolean).join(", ");
    return (
      <Pressable
        key={`${secao}-${p.periodo_inicio}`}
        testID={`periodo-${secao}-${p.periodo_inicio}`}
        accessibilityRole="radio"
        accessibilityState={{ checked: marcado, selected: marcado }}
        accessibilityLabel={rotulo}
        onPress={() => aoEscolher(p)}
        style={comFoco([styles.opcao, marcado && styles.opcaoMarcada], styles.foco)}
      >
        <MaterialIcons name={marcado ? "radio-button-checked" : "radio-button-unchecked"} size={tamanho.iconeGrande} color={marcado ? tema.cor.link : tema.cor["borda-forte"]} accessible={false} />
        {/* Sem `numberOfLines`: com fonte grande o texto quebra em duas linhas. */}
        <View style={styles.textos}>
          <Text style={styles.opcaoTexto}>{p.periodo_texto}</Text>
          {enviado || marcado ? (
            <View style={styles.marcas}>
              {enviado && (
                <View style={styles.marca}>
                  <MaterialIcons name="check" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
                  <Text style={styles.marcaTexto}>Enviado</Text>
                </View>
              )}
              {marcado && <Text style={styles.marcaTexto}>Selecionado</Text>}
            </View>
          ) : null}
        </View>
      </Pressable>
    );
  };

  return (
    <Modal visible={visivel} transparent animationType="none" onRequestClose={aoFechar} accessibilityViewIsModal>
      <View style={styles.fundo}>
        <Pressable testID="fundo-folha" accessible={false} focusable={false} {...FOCAVEL} importantForAccessibility="no" aria-hidden onPress={aoFechar} style={StyleSheet.absoluteFill} />
        <View role="dialog" aria-modal aria-label={TITULO_FOLHA} testID="folha-periodo" style={styles.folha}>
          <Text ref={titulo} {...FOCAVEL} accessibilityRole="header" style={styles.titulo}>
            {TITULO_FOLHA}
          </Text>
          <ScrollView style={styles.rolagem} contentContainerStyle={styles.lista}>
            <View role="radiogroup" aria-label={TITULO_FOLHA} style={styles.lista}>
              {enviados.length > 0 && (
                <>
                  <Text accessibilityRole="header" style={styles.sobretitulo}>
                    JÁ ENVIADOS
                  </Text>
                  {enviados.map((p) => linha(p, "enviado"))}
                </>
              )}
              {recentes.length > 0 && (
                <>
                  <Text accessibilityRole="header" style={styles.sobretitulo}>
                    ÚLTIMAS 12 SEMANAS
                  </Text>
                  {recentes.map((p) => linha(p, "recente"))}
                </>
              )}
            </View>
          </ScrollView>
          <Pressable testID="fechar-folha" accessibilityRole="button" onPress={aoFechar} style={comFoco([styles.fechar], styles.foco)}>
            <Text style={styles.fecharTexto}>Fechar</Text>
          </Pressable>
        </View>
      </View>
    </Modal>
  );
}

function criarEstilos({ cor }: Tema, computador: boolean) {
  return StyleSheet.create({
    fundo: { flex: 1, backgroundColor: "rgba(0,0,0,0.5)", justifyContent: computador ? "center" : "flex-end", alignItems: "center" },
    folha: {
      width: "100%",
      maxWidth: 400,
      maxHeight: "85%",
      padding: espaco[4],
      gap: espaco[2],
      backgroundColor: cor.superficie,
      borderTopLeftRadius: raio.cartao,
      borderTopRightRadius: raio.cartao,
      ...(computador ? { borderBottomLeftRadius: raio.cartao, borderBottomRightRadius: raio.cartao } : {}),
      borderWidth: borda.fina,
      borderColor: cor.borda,
    },
    titulo: { ...fonte["titulo-secao"], color: cor.texto },
    rolagem: { flexGrow: 0 },
    lista: { gap: espaco[1] },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"], marginTop: espaco[2] },
    opcao: { minHeight: 56, flexDirection: "row", alignItems: "center", gap: espaco[3], paddingHorizontal: espaco[3], paddingVertical: espaco[2], borderRadius: raio.bloco, borderWidth: 2, borderColor: "transparent" },
    opcaoMarcada: { backgroundColor: cor["marca-suave"], borderColor: cor.link },
    textos: { flex: 1, gap: espaco[1] },
    opcaoTexto: { ...fonte.corpo, color: cor.texto },
    marcas: { flexDirection: "row", flexWrap: "wrap", gap: espaco[3] },
    marca: { flexDirection: "row", alignItems: "center", gap: espaco[1] },
    marcaTexto: { ...fonte.rotulo, color: cor.link },
    fechar: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    fecharTexto: { ...fonte.botao, color: cor.texto },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
