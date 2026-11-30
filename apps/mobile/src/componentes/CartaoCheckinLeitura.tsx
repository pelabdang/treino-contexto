// "O que o aluno respondeu" (ficha do aluno, #708, spec docs/design/telas/professor-e-conexoes.md): o check-in do treino em LEITURA, sem editar, apagar nem
// fazer. Os textos (PSE, sensação, atalhos, observação) vêm da API. A observação livre só aparece aqui, dentro do treino aberto, nunca em lista.
import { MaterialIcons } from "@expo/vector-icons";
import type { Atividade } from "@treino/api-client";
import { useMemo } from "react";
import { StyleSheet, Text, View } from "react-native";

import { observacaoDoCheckin, pseDoCheckin } from "../checkin/escala";
import { registradoDepois } from "../checkin/tardio";
import { borda, espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";

export function CartaoCheckinLeitura({ atividade }: { atividade: Atividade }) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const { checkin, carga_pse: carga } = atividade;
  if (!checkin) {
    return (
      <View testID="cartao-checkin-leitura" style={styles.cartao}>
        <View style={styles.nota}>
          <MaterialIcons name="assignment" size={tamanho.iconeMedio} color={tema.cor.texto} accessible={false} />
          <Text style={styles.nota_texto}>Sem check-in neste treino.</Text>
        </View>
      </View>
    );
  }
  const obs = observacaoDoCheckin(checkin);
  return (
    <>
      <View testID="cartao-checkin-leitura" style={styles.cartao}>
        <Linha styles={styles} rotulo="Esforço (PSE)" valor={pseDoCheckin(checkin)} />
        <Linha styles={styles} rotulo="Sensação" valor={checkin.sensacao_texto} />
        <Linha styles={styles} rotulo="Observação" valor={obs.linha} />
        {obs.texto ? <Text style={styles.corpo}>{obs.texto}</Text> : null}
        {registradoDepois(checkin) && (
          <View testID="registrado-depois" style={styles.nota}>
            <MaterialIcons name="schedule" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
            <Text style={styles.secundario}>Registrado depois</Text>
          </View>
        )}
      </View>
      {carga && carga.estado !== "sem_checkin" && (
        <View testID="cartao-carga-pse-leitura" style={styles.cartao}>
          {carga.estado === "calculada" && carga.valor_texto ? <Text style={styles.destaque}>{carga.valor_texto}</Text> : null}
          <Text style={styles.secundario}>{carga.texto}</Text>
        </View>
      )}
    </>
  );
}

type Estilos = ReturnType<typeof criarEstilos>;

function Linha({ styles, rotulo, valor }: { styles: Estilos; rotulo: string; valor: string }) {
  return (
    <View style={styles.linha}>
      <Text style={styles.rotulo}>{rotulo}</Text>
      <Text style={styles.valor}>{valor}</Text>
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2], marginTop: espaco[2] },
    linha: { flexDirection: "row", justifyContent: "space-between", gap: espaco[3] },
    rotulo: { ...fonte.corpo, color: cor["texto-2"] },
    valor: { ...fonte["corpo-forte"], color: cor.texto, flexShrink: 1, textAlign: "right" },
    corpo: { ...fonte.corpo, color: cor.texto },
    destaque: { ...fonte["numero-grande"], color: cor.texto },
    secundario: { ...fonte.corpo, color: cor["texto-2"] },
    nota: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    nota_texto: { ...fonte.corpo, color: cor.texto, flex: 1 },
  });
}
