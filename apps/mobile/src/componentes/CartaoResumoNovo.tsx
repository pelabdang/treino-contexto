// Cartão do resumo no Início (#759, ADR 0019, item 6). Só existe quando a API manda `resumo_novo` (novo ou editado pelo professor):
// o app não calcula período, não decide o que é novo e não tem "dispensar". Ele some depois que o atleta abre o resumo.
import { useMemo } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { TITULO_RESUMO, type ResumoItem } from "../resumos/api";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";

export function CartaoResumoNovo({ resumo, aoLer }: { resumo: ResumoItem; aoLer: () => void }) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const titulo = TITULO_RESUMO[resumo.escopo] ?? "Resumo";
  return (
    <View testID="cartao-resumo-novo" style={styles.cartao}>
      <Text accessibilityRole="header" style={styles.sobretitulo}>
        {titulo.toUpperCase()}
      </Text>
      <Text style={styles.periodo}>{resumo.periodo_texto}</Text>
      <Text style={styles.texto}>{resumo.do_professor ? "Seu professor escreveu um resumo." : "Peça um resumo da IA."}</Text>
      <Pressable
        testID="ler-resumo"
        accessibilityRole="button"
        accessibilityLabel={`Ler resumo, ${resumo.periodo_texto}`}
        onPress={aoLer}
        style={comFoco(styles.link, styles.foco)}
      >
        <Text style={styles.linkTexto}>Ler resumo ›</Text>
      </Pressable>
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    cartao: { gap: espaco[1], padding: espaco[4], borderRadius: raio.cartao, borderWidth: borda.fina, borderColor: cor.borda, backgroundColor: cor.superficie },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"] },
    periodo: { ...fonte["titulo-secao"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor.texto },
    link: { minHeight: tamanho.botaoAltura, justifyContent: "center", alignSelf: "flex-start" },
    linkTexto: { ...fonte.botao, color: cor.link },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
