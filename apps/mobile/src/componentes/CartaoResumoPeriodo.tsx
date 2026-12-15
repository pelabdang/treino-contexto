// Cartão "Resumo do período" do professor (#773, spec Parte 4, seção 5): só leitura, uma linha de lista por frase da API, na ordem que ela mandar.
// Nunca `numberOfLines`: o professor lê a frase inteira. Sem frases, só o `sem_treinos_texto`; sem os dois, o cartão não aparece.
import { useMemo } from "react";
import { StyleSheet, Text, View } from "react-native";

import type { EscopoPeriodo, ResumoPeriodo } from "../feedbackProfessor/periodo";
import { borda, espaco, fonte, raio, useTema, type Tema } from "../tema";

/** Plano B da quinzena: a frase de diferença da forma diz "do domingo anterior"; a linha some quando a API mandar "à quinzena" (pedido ao Caio). */
export const LINHA_QUINZENA = "Na quinzena, a diferença da forma é em relação ao domingo anterior à quinzena.";

type Props = { resumo: ResumoPeriodo | null | undefined; escopo: EscopoPeriodo };

export function CartaoResumoPeriodo({ resumo, escopo }: Props) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const frases = resumo?.frases ?? [];
  const semTreinos = resumo?.sem_treinos_texto?.trim() ? resumo.sem_treinos_texto : null;
  if (frases.length === 0 && !semTreinos) return null;
  const planoB = escopo === "quinzena" && frases.length > 0 && !frases.some((f) => f.includes("à quinzena"));
  return (
    <View style={styles.coluna}>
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
      {planoB ? (
        <Text testID="linha-quinzena" style={styles.legenda}>
          {LINHA_QUINZENA}
        </Text>
      ) : null}
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    coluna: { gap: espaco[2] },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2] },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"] },
    lista: { gap: espaco[2] },
    item: { flexDirection: "row", gap: espaco[2], alignItems: "flex-start" },
    marcador: { ...fonte.corpo, color: cor.texto },
    corpo: { ...fonte.corpo, color: cor.texto, flex: 1 },
    legenda: { ...fonte.rotulo, color: cor["texto-2"] },
  });
}
