// Conexões do atleta (spec docs/design/telas/professor-e-conexoes.md, "Atleta: lista de conexões"). Nesta issue (#664) só a entrada do fluxo:
// o botão "Tenho um código" e a faixa "Você está conectado a ...". A lista de conexões, o desfazer e a linha "Seu professor" são da #665.
import { useMemo } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { MaterialIcons } from "@expo/vector-icons";

import type { Aviso } from "../conexoes/passagem";
import { comFoco } from "../tema/foco";
import { Faixa } from "./Faixa";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  aviso?: Aviso | null;
  aoVoltar: () => void;
  aoTerCodigo: () => void;
};

export function TelaConexoes({ aviso = null, aoVoltar, aoTerCodigo }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  return (
    <ScrollView testID="tela-conexoes" contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel="Voltar para Conta" onPress={aoVoltar} style={comFoco(styles.voltar, styles.foco)}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>Conta</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.titulo}>
          Conexões
        </Text>
        {aviso?.tipo === "conectado" && <Faixa tipo="info" testID="faixa-conectado" texto={`Você está conectado a ${aviso.nome}.`} />}
        <Pressable testID="tenho-um-codigo" accessibilityRole="button" onPress={aoTerCodigo} style={comFoco([styles.botao, styles.primario], styles.foco)}>
          <Text style={styles.primarioTexto}>Tenho um código</Text>
        </Pressable>
      </View>
    </ScrollView>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignItems: "center" },
    coluna: { width: "100%", maxWidth: larguraConteudoMax, gap: espaco[3] },
    voltar: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", gap: espaco[1], alignSelf: "flex-start" },
    voltarTexto: { ...fonte.botao, color: cor.link },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao, borderWidth: borda.fina, borderColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
