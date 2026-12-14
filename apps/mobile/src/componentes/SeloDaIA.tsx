// Selo "DA IA" (ícone e palavra) comum ao cartão do atleta e ao bloco do professor (#804): o mesmo tamanho nos dois lados.
import { MaterialIcons } from "@expo/vector-icons";
import { useMemo } from "react";
import { StyleSheet, Text, View } from "react-native";

import { espaco, fonte, tamanho, useTema, type Tema } from "../tema";

export function SeloDaIA() {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  return (
    <View accessible accessibilityLabel="Gerado pela IA" style={styles.selo}>
      <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={tema.cor.texto} accessible={false} />
      <Text style={styles.texto}>DA IA</Text>
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    selo: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    texto: { ...fonte.sobretitulo, color: cor.texto },
  });
}
