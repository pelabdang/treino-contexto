// Cartão "Resumo do período" do professor (#773, spec Parte 4, seção 5): só leitura, uma linha de lista por frase da API, na ordem que ela mandar.
// Nunca `numberOfLines`: o professor lê a frase inteira. Sem frases, só o `sem_treinos_texto`; sem os dois, o cartão não aparece.
import { useMemo } from "react";
import { StyleSheet, Text, View } from "react-native";

import type { ResumoPeriodo } from "../feedbackProfessor/periodo";
import { borda, espaco, fonte, raio, useTema, type Tema } from "../tema";

type Props = { resumo: ResumoPeriodo | null | undefined };

export function CartaoResumoPeriodo({ resumo }: Props) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const frases = resumo?.frases ?? [];
  const semTreinos = resumo?.sem_treinos_texto?.trim() ? resumo.sem_treinos_texto : null;
  if (frases.length === 0 && !semTreinos) return null;
  return (
    <>
      <View testID="resumo-periodo" style={styles.cartao}>
        <Text accessibilityRole="header" style={styles.sobretitulo}>
          RESUMO DO PERÍODO
        </Text>
        {frases.length === 0 ? (
          <Text testID="sem-treinos" style={styles.corpo}>
            {semTreinos}
          </Text>
        ) : (
          <View role="list" style={styles.lista}>
            {frases.map((f, i) => (
              <View key={i} role="listitem" accessible accessibilityLabel={`${f}. Item ${i + 1} de ${frases.length}`} testID={`frase-${i}`} style={styles.item}>
                <Text accessibilityElementsHidden importantForAccessibility="no" style={styles.marcador}>
                  {"•"}
                </Text>
                <Text style={styles.corpo}>{f}</Text>
              </View>
            ))}
          </View>
        )}
      </View>
    </>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2] },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"] },
    lista: { gap: espaco[2] },
    item: { flexDirection: "row", gap: espaco[2], alignItems: "flex-start" },
    marcador: { ...fonte.corpo, color: cor.texto },
    corpo: { ...fonte.corpo, color: cor.texto, flex: 1 },
  });
}
