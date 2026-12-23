// Cartão "Feedback" do atleta (#759, ADR 0019, spec docs/design/telas/feedback-professor.md, Parte 2): o do professor em cima; embaixo,
// "Gerar feedback da IA". O texto da IA só aparece depois do toque (ou se a API disser que o atleta já pediu), sempre com o selo "Da IA".
// O app não gera, não corta nem confere texto, e não guarda nada fora da memória.
import { MaterialIcons } from "@expo/vector-icons";
import { useEffect, useMemo, useRef, useState } from "react";
import { AccessibilityInfo, Platform, Pressable, StyleSheet, Text, View } from "react-native";

import { textoDaIa, type FeedbackIa, type FeedbackProfessor, type ResultadoIa } from "../feedbackAluno/api";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, raio, tamanho, useTema, type Tema } from "../tema";
import { Faixa } from "./Faixa";
import { SeloDaIA } from "./SeloDaIA";

export const TEXTO_RODAPE_IA = "Gerado pela IA a partir dos seus dados. Não é uma recomendação.";
export const TEXTO_INDISPONIVEL = "Não foi possível gerar agora. Tente de novo mais tarde.";
export const TEXTO_ERRO = "Não foi possível gerar. Tente de novo.";
export const TEXTO_SEM_INTERNET = "Sem conexão com a internet. Confira o sinal e tente de novo.";
export const TEXTO_LIMITE = "Muitos pedidos agora.";

type Props = {
  professores: FeedbackProfessor[];
  /** `null` ou ausente: não elegível, sem botão. */
  ia: FeedbackIa | null | undefined;
  /** O toque no botão. */
  gerar: () => Promise<ResultadoIa>;
  /** Linha mostrada antes do toque quando não há texto de professor. */
  convite: string;
  /** Resumo aberto pelo botão do cartão do Início (#774): o pedido sai sozinho ao abrir, uma vez, se o botão está na tela. */
  pedirAoAbrir?: boolean;
  /** Tela que já tem título próprio (resumo): "Feedback" segue só para o leitor de tela. */
  tituloOculto?: boolean;
};

export function CartaoFeedbackAluno({ professores, ia, gerar, convite, pedirAoAbrir = false, tituloOculto = false }: Props) {
  const tema = useTema();
  const styles = useMemo(() => criarEstilos(tema), [tema]);
  const [gerando, setGerando] = useState(false);
  const [limite, setLimite] = useState<string | null>(null);
  const [falha, setFalha] = useState<{ tipo: "info" | "erro"; texto: string } | null>(null);
  const [anuncio, setAnuncio] = useState("");
  // O resultado do toque vale até a tela receber um `ia` novo da API (que então manda: pode ter ficado desatualizado).
  const [gerado, setGerado] = useState<{ base: Props["ia"]; valor: FeedbackIa } | null>(null);
  const atual = useRef(ia);
  useEffect(() => {
    atual.current = ia;
  }, [ia]);
  const emCurso = useRef(false);

  const valor = gerado && gerado.base === ia ? gerado.valor : ia;
  const texto = textoDaIa(valor);

  // Android: a região viva (a do cartão, no sucesso; a da própria Faixa, nos avisos) é lida quando muda. iOS e web: `announceForAccessibility`.
  const anunciar = (frase: string) => {
    if (Platform.OS === "android") return;
    try {
      AccessibilityInfo.announceForAccessibility?.(frase);
    } catch {
      // sem leitor de tela
    }
  };
  const falhar = (tipo: "info" | "erro", frase: string) => {
    setFalha({ tipo, texto: frase });
    anunciar(frase);
  };

  const pedir = async () => {
    if (emCurso.current) return;
    emCurso.current = true;
    setGerando(true);
    setFalha(null);
    setAnuncio("");
    const r = await gerar();
    emCurso.current = false;
    setGerando(false);
    if (r.ok) {
      if (textoDaIa(r.dados)) {
        setGerado({ base: atual.current, valor: r.dados });
        setAnuncio("Feedback da IA pronto.");
        anunciar("Feedback da IA pronto.");
      } else {
        falhar("info", r.dados?.mensagem || TEXTO_INDISPONIVEL);
      }
    } else if (r.erro.tipo === "limite") {
      const frase = r.erro.espere_texto ? `${TEXTO_LIMITE} ${r.erro.espere_texto}` : TEXTO_LIMITE;
      setLimite(frase);
      anunciar(frase);
    } else {
      falhar("erro", r.erro.tipo === "rede" ? TEXTO_SEM_INTERNET : TEXTO_ERRO);
    }
  };

  // Aberto pelo botão do cartão do Início: pede uma vez, quando o botão está na tela. Sem o botão (IA em dia, ou sem treino), não há pedido.
  const pedirAoAbrirFeito = useRef(false);
  const pedirRef = useRef(pedir);
  useEffect(() => {
    pedirRef.current = pedir;
  });
  const podePedirAoAbrir = pedirAoAbrir && !!valor && !texto;
  useEffect(() => {
    if (!podePedirAoAbrir || pedirAoAbrirFeito.current) return;
    pedirAoAbrirFeito.current = true;
    void pedirRef.current();
  }, [podePedirAoAbrir]);

  if (!professores.length && !valor) return null;

  return (
    <View testID="cartao-feedback-aluno" style={styles.cartao}>
      <Text testID="feedback-anuncio" accessibilityLiveRegion="polite" style={styles.anuncio}>
        {anuncio}
      </Text>
      <Text accessibilityRole="header" style={[styles.titulo, tituloOculto && styles.anuncio]}>
        Feedback
      </Text>
      {professores.map((p, i) => (
        <View key={i} testID="bloco-professor" style={[styles.bloco, i > 0 && styles.divisoria]}>
          <View style={styles.linha}>
            <MaterialIcons name="person-outline" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
            <Text style={styles.sobretitulo}>DO SEU PROFESSOR</Text>
          </View>
          {p.autor_texto ? <Text style={styles.rotulo}>{p.autor_texto}</Text> : null}
          <Text selectable style={styles.texto}>
            {p.texto}
          </Text>
          {p.editado_texto ? <Text style={styles.rotulo}>{p.editado_texto}</Text> : null}
        </View>
      ))}
      {texto ? (
        <View testID="bloco-ia" style={styles.blocoIa}>
          <SeloDaIA />
          <Text testID="texto-ia" selectable style={styles.texto}>
            {texto}
          </Text>
          <Text style={styles.rotulo}>{valor?.rodape_texto || TEXTO_RODAPE_IA}</Text>
        </View>
      ) : (
        valor && (
          <View style={[styles.bloco, professores.length > 0 && styles.divisoria]}>
            {!professores.length && <Text style={styles.texto}>{convite}</Text>}
            {limite ? <Faixa testID="faixa-limite" tipo="info" texto={limite} /> : falha && <Faixa testID="faixa-ia" tipo={falha.tipo} texto={falha.texto} />}
            <Pressable
              testID="gerar-feedback-ia"
              accessibilityRole="button"
              accessibilityState={{ disabled: gerando || !!limite, busy: gerando }}
              disabled={gerando || !!limite}
              onPress={() => void pedir()}
              style={comFoco([styles.botao, (gerando || !!limite) && styles.botaoDesligado], styles.foco)}
            >
              <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={gerando || limite ? tema.cor["texto-2"] : tema.cor.link} accessible={false} />
              <Text style={[styles.botaoTexto, (gerando || !!limite) && styles.botaoTextoDesligado]}>{gerando ? "Gerando..." : "Gerar feedback da IA"}</Text>
            </Pressable>
          </View>
        )
      )}
    </View>
  );
}

function criarEstilos({ cor }: Tema) {
  return StyleSheet.create({
    cartao: { marginTop: espaco[4], padding: espaco[4], gap: espaco[3], borderRadius: raio.cartao, borderWidth: borda.fina, borderColor: cor.borda, backgroundColor: cor.superficie },
    anuncio: { position: "absolute", width: 1, height: 1, overflow: "hidden" },
    titulo: { ...fonte["titulo-secao"], color: cor.texto },
    bloco: { gap: espaco[2] },
    divisoria: { borderTopWidth: borda.fina, borderTopColor: cor.borda, paddingTop: espaco[3] },
    blocoIa: { gap: espaco[2], padding: espaco[3], borderRadius: raio.bloco, backgroundColor: cor["superficie-2"] },
    linha: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"] },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    texto: { ...fonte.corpo, color: cor.texto, maxWidth: 640 },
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
    botaoDesligado: { borderColor: cor.borda, backgroundColor: cor["superficie-2"] },
    botaoTexto: { ...fonte.botao, color: cor.link },
    botaoTextoDesligado: { color: cor["texto-2"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
