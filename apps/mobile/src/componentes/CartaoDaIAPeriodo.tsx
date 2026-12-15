// Cartão "Da IA" do professor no período (#773, spec Parte 4, seção 7): só leitura, recolhido por padrão, só quando `feedback_ia` vem com
// o texto e a marca `origem_texto = "ia"`. Sem botão de copiar nem de usar o texto: o texto enviado é do professor. Não diz quando nem se o aluno pediu.
import { MaterialIcons } from "@expo/vector-icons";
import { useMemo, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import type { FeedbackDaIA } from "../feedbackProfessor/api";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";
import { RODAPE_DA_IA } from "./BlocoDaIAParaProfessor";

export function CartaoDaIAPeriodo({ feedback }: { feedback: FeedbackDaIA | null | undefined }) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const [aberto, setAberto] = useState(false);
  if (!feedback?.texto || feedback.origem_texto !== "ia") return null;
  return (
    <View testID="cartao-da-ia" style={styles.cartao}>
      <Pressable
        testID="da-ia-alternar"
        accessibilityRole="button"
        accessibilityLabel={`Gerado pela IA, ${aberto ? "expandido" : "recolhido"}`}
        accessibilityState={{ expanded: aberto }}
        onPress={() => setAberto((a) => !a)}
        style={comFoco(styles.cabeca, styles.foco)}
      >
        <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={tema.cor.texto} accessible={false} />
        <Text style={styles.selo}>DA IA</Text>
        <Text style={styles.acao}>{aberto ? "Ocultar" : "Mostrar"}</Text>
        <MaterialIcons name={aberto ? "expand-less" : "expand-more"} size={tamanho.iconeGrande} color={tema.cor.texto} accessible={false} />
      </Pressable>
      {aberto && (
        <View style={styles.corpo}>
          <Text testID="texto-da-ia" selectable style={styles.texto}>
            {feedback.texto}
          </Text>
          <Text style={styles.rodape}>{feedback.rodape_texto?.trim() || RODAPE_DA_IA}</Text>
        </View>
      )}
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    cartao: { backgroundColor: cor["superficie-2"], borderRadius: raio.bloco, borderWidth: borda.fina, borderColor: cor.borda },
    cabeca: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", gap: espaco[2], paddingHorizontal: espaco[3] },
    selo: { ...fonte.sobretitulo, color: cor.texto, flex: 1 },
    acao: { ...fonte.rotulo, color: cor.texto },
    corpo: { paddingHorizontal: espaco[3], paddingBottom: espaco[3], gap: espaco[2] },
    texto: { ...fonte.corpo, color: cor.texto },
    rodape: { ...fonte.rotulo, color: cor["texto-2"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
