// Feedback no treino do aluno, visto pelo professor (#758): o que ele escreveu, o da IA que o aluno gerou e o botão de escrever.
// A API real manda `feedback_professor` (lista) e `feedback_ia` (PR #771); sem esses campos (cliente gerado antigo) fica o cartão "Feedback" de sempre, mais o botão.
// `multiesporte_pai` e `troca` não são elegíveis (ADR 0019, item 2): sem botão.
import { MaterialIcons } from "@expo/vector-icons";
import type { Atividade, FeedbackTreino } from "@treino/api-client";
import { useMemo } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import type { FeedbackDaIA, FeedbackDoProfessor } from "../feedbackProfessor/api";
import { borda, espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";
import { comFoco } from "../tema/foco";
import { BlocoDaIAParaProfessor } from "./BlocoDaIAParaProfessor";
import { CartaoFeedback } from "./CartaoFeedback";
import { Faixa } from "./Faixa";

// A API devolve ao professor só o dele (ADR 0019); aceita o objeto ou a lista de um item (a leitura do atleta, #759, supõe lista).
type ComFeedback = Atividade & { feedback_professor?: FeedbackDoProfessor | FeedbackDoProfessor[] | null; feedback_ia?: FeedbackDaIA | null };

const NAO_ELEGIVEIS = ["multiesporte_pai", "troca"];

type Props = {
  atividade: Atividade;
  aviso?: string | null;
  aoEscrever?: () => void;
  aoAtualizar?: () => Promise<FeedbackTreino | null | undefined>;
};

export function FeedbackNoTreinoDoAluno({ atividade, aviso, aoEscrever, aoAtualizar }: Props) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const dados = atividade as ComFeedback;
  const contratoNovo = "feedback_professor" in dados || "feedback_ia" in dados;
  const meu = Array.isArray(dados.feedback_professor) ? dados.feedback_professor[0] : dados.feedback_professor;
  const daIA = dados.feedback_ia?.texto && dados.feedback_ia.origem_texto ? dados.feedback_ia : null;
  const botao = aoEscrever && !NAO_ELEGIVEIS.includes(atividade.subtipo ?? "") ? (
    <Pressable testID="escrever-feedback" accessibilityRole="button" onPress={aoEscrever} style={comFoco(styles.botao, styles.foco)}>
      <MaterialIcons name="edit" size={tamanho.iconeMedio} color={tema.cor["sobre-botao"]} accessible={false} />
      <Text style={styles.botaoTexto}>{meu ? "Editar feedback" : "Escrever feedback"}</Text>
    </Pressable>
  ) : null;
  const faixa = aviso ? <Faixa tipo="info" testID="faixa-feedback-enviado" texto={aviso} /> : null;

  if (!contratoNovo) {
    return (
      <View style={styles.solto}>
        {faixa}
        <CartaoFeedback feedback={atividade.feedback} aoAtualizar={aoAtualizar} />
        {botao}
      </View>
    );
  }
  if (!botao && !meu && !daIA && !faixa) return null;
  return (
    <View style={styles.solto}>
      {faixa}
      <View testID="feedback-do-aluno" style={styles.cartao}>
        <Text accessibilityRole="header" style={styles.titulo}>
          Feedback
        </Text>
        {meu ? (
          <View testID="feedback-escrito" style={styles.bloco}>
            <Text style={styles.sobretitulo}>Do professor</Text>
            {meu.enviado_texto ? <Text style={styles.legenda}>{meu.enviado_texto}</Text> : null}
            <Text selectable style={styles.texto}>
              {meu.texto}
            </Text>
            {meu.editado_texto ? <Text style={styles.legenda}>{meu.editado_texto}</Text> : null}
          </View>
        ) : null}
        <BlocoDaIAParaProfessor feedback={daIA} />
        {botao}
      </View>
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    solto: { marginTop: espaco[3], gap: espaco[3] },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[3] },
    titulo: { ...fonte["titulo-secao"], color: cor.texto },
    bloco: { gap: espaco[1] },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"], textTransform: "uppercase" },
    legenda: { ...fonte.rotulo, color: cor["texto-2"] },
    texto: { ...fonte.corpo, color: cor.texto },
    botao: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: espaco[2], borderRadius: raio.botao, backgroundColor: cor.botao, paddingHorizontal: espaco[4] },
    botaoTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
