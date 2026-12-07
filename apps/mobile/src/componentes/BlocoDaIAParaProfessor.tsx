// O feedback da IA que o aluno gerou, visto pelo professor (#758, ADR 0019): selo com ícone e a palavra "Da IA", fundo próprio, sem dizer quando
// foi pedido. Sem a marca da API (`origem_texto`) o texto não aparece. O rodapé é neutro (quem lê é o professor, sobre o aluno).
import { MaterialIcons } from "@expo/vector-icons";
import { useMemo } from "react";
import { StyleSheet, Text, View } from "react-native";

import type { FeedbackDaIA } from "../feedbackProfessor/api";
import { espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";

export const RODAPE_DA_IA = "Gerado pela IA a partir dos dados do aluno. Não é uma recomendação.";

export function BlocoDaIAParaProfessor({ feedback }: { feedback: FeedbackDaIA | null | undefined }) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  if (!feedback?.texto || !feedback.origem_texto) return null;
  return (
    <View testID="bloco-da-ia" style={styles.bloco}>
      <View accessible accessibilityLabel="Gerado pela IA" style={styles.selo}>
        <MaterialIcons name="auto-awesome" size={tamanho.iconePequeno} color={tema.cor.texto} accessible={false} />
        <Text style={styles.seloTexto}>Da IA</Text>
      </View>
      <Text testID="texto-da-ia" selectable style={styles.texto}>
        {feedback.texto}
      </Text>
      <Text style={styles.rodape}>{RODAPE_DA_IA}</Text>
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    bloco: { backgroundColor: cor["superficie-2"], borderRadius: raio.bloco, padding: espaco[3], gap: espaco[2] },
    selo: { flexDirection: "row", alignItems: "center", gap: espaco[1] },
    seloTexto: { ...fonte.sobretitulo, color: cor.texto, textTransform: "uppercase" },
    texto: { ...fonte.corpo, color: cor.texto },
    rodape: { ...fonte.rotulo, color: cor["texto-2"] },
  });
}
