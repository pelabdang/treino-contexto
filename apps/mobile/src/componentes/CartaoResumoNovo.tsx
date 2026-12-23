// Cartão do resumo no Início (#774, spec feedback-professor.md "Resumos semanal e quinzenal no app do atleta", ADR 0019 item 6). Só existe quando a API
// manda `resumo_novo`: o app não calcula período, não decide o que é novo e não tem "Agora não". Dois jeitos, pelo `do_professor` da API:
// com texto do professor, "Ler resumo"; sem ele, o botão "Gerar feedback da IA", que abre a tela e já faz o pedido (o "visto" só depois da resposta).
import { MaterialIcons } from "@expo/vector-icons";
import { useMemo } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { TITULO_RESUMO, type ItemResumo } from "../resumos/api";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";

export const TEXTO_RESUMO_DO_PROFESSOR = "Seu professor escreveu um resumo.";

export function CartaoResumoNovo({ resumo, aoAbrir }: { resumo: ItemResumo; aoAbrir: (gerar: boolean) => void }) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const titulo = TITULO_RESUMO[resumo.escopo] ?? "Resumo";
  return (
    <View testID="cartao-resumo-novo" style={styles.cartao}>
      <Text accessibilityRole="header" style={styles.sobretitulo}>
        {titulo.toUpperCase()}
      </Text>
      <Text style={styles.periodo}>{resumo.periodo_texto}</Text>
      {resumo.do_professor ? (
        <>
          <Text style={styles.texto}>{TEXTO_RESUMO_DO_PROFESSOR}</Text>
          <Pressable
            testID="ler-resumo"
            accessibilityRole="button"
            accessibilityLabel={`Ler resumo, ${resumo.periodo_texto}`}
            onPress={() => aoAbrir(false)}
            style={comFoco(styles.link, styles.foco)}
          >
            <Text style={styles.linkTexto}>Ler resumo ›</Text>
          </Pressable>
        </>
      ) : (
        <Pressable
          testID="gerar-resumo-ia"
          accessibilityRole="button"
          accessibilityLabel={`Gerar feedback da IA, ${resumo.periodo_texto}`}
          onPress={() => aoAbrir(true)}
          style={comFoco(styles.botao, styles.foco)}
        >
          <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.botaoTexto}>Gerar feedback da IA</Text>
        </Pressable>
      )}
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    cartao: { gap: espaco[2], padding: espaco[4], borderRadius: raio.cartao, borderWidth: borda.fina, borderColor: cor.borda, backgroundColor: cor.superficie },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"] },
    periodo: { ...fonte["titulo-secao"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor.texto },
    link: { minHeight: tamanho.botaoAltura, justifyContent: "center", alignSelf: "flex-start" },
    linkTexto: { ...fonte.botao, color: cor.link },
    botao: {
      minHeight: tamanho.botaoAltura,
      flexDirection: "row",
      gap: espaco[2],
      justifyContent: "center",
      alignItems: "center",
      alignSelf: "stretch",
      paddingHorizontal: espaco[4],
      borderRadius: raio.botao,
      borderWidth: borda.fina,
      borderColor: cor["borda-forte"],
      backgroundColor: cor.superficie,
    },
    botaoTexto: { ...fonte.botao, color: cor.link },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
