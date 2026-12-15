// Diálogo de confirmação de uma ação que não se desfaz (cancelar convite, desfazer conexão). Mesmo desenho do `DialogoSair`: o botão principal
// é o que NÃO faz a ação (`rotuloManter`), o foco entra no título e Esc/voltar fecha.
import { type ComponentRef, useEffect, useMemo, useRef } from "react";
import { Modal, Pressable, StyleSheet, Text, useWindowDimensions, View } from "react-native";

import { FOCAVEL, focar } from "../navegacao/foco";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, larguraMargemGrande, raio, tamanho, useTema, type Tema } from "../tema";

type Props = {
  visivel: boolean;
  titulo: string;
  texto: string;
  rotuloManter: string;
  rotuloConfirmar: string;
  aoManter: () => void;
  aoConfirmar: () => void;
  /** O foco entra no botão seguro em vez do título (spec do feedback do professor). */
  focoNoManter?: boolean;
};

export function DialogoConfirmar({ visivel, titulo, texto, rotuloManter, rotuloConfirmar, aoManter, aoConfirmar, focoNoManter = false }: Props) {
  const tema = useTema();
  const { width, fontScale } = useWindowDimensions();
  const computador = width >= larguraMargemGrande;
  // Com fonte grande (a partir de 1,3x) os botões não cabem lado a lado: empilham, o seguro em cima. Nos tamanhos normais nada muda.
  const empilhar = fontScale > 1.3;
  const styles = useMemo(() => criarEstilos(tema, computador, empilhar), [tema, computador, empilhar]);
  const cabeca = useRef<ComponentRef<typeof Text>>(null);
  const manter = useRef<ComponentRef<typeof View>>(null);
  useEffect(() => {
    if (!visivel) return;
    const t = setTimeout(() => focar(focoNoManter ? manter.current : cabeca.current), 0);
    return () => clearTimeout(t);
  }, [visivel, focoNoManter]);
  return (
    <Modal visible={visivel} transparent animationType="none" onRequestClose={aoManter} accessibilityViewIsModal>
      <View style={styles.fundo}>
        <View role="dialog" aria-modal aria-label={titulo} testID="dialogo-confirmar" style={styles.caixa}>
          <Text ref={cabeca} {...FOCAVEL} accessibilityRole="header" style={styles.titulo}>
            {titulo}
          </Text>
          <Text style={styles.texto}>{texto}</Text>
          <View style={styles.botoes}>
            <Pressable ref={manter} testID="manter" accessibilityRole="button" onPress={aoManter} style={comFoco([styles.botao, styles.primario], styles.foco)}>
              <Text style={styles.primarioTexto}>{rotuloManter}</Text>
            </Pressable>
            <Pressable testID="confirmar" accessibilityRole="button" onPress={aoConfirmar} style={comFoco([styles.botao, styles.secundario], styles.foco)}>
              <Text style={styles.secundarioTexto}>{rotuloConfirmar}</Text>
            </Pressable>
          </View>
        </View>
      </View>
    </Modal>
  );
}

function criarEstilos({ cor }: Tema, computador: boolean, empilhar: boolean) {
  return StyleSheet.create({
    fundo: { flex: 1, backgroundColor: "rgba(0,0,0,0.5)", justifyContent: computador ? "center" : "flex-end", alignItems: "center" },
    caixa: {
      width: "100%",
      maxWidth: 400,
      padding: espaco[4],
      gap: espaco[3],
      backgroundColor: cor.superficie,
      borderWidth: borda.fina,
      borderColor: cor.borda,
      borderTopLeftRadius: raio.cartao,
      borderTopRightRadius: raio.cartao,
      ...(computador ? { borderBottomLeftRadius: raio.cartao, borderBottomRightRadius: raio.cartao } : {}),
    },
    titulo: { ...fonte["titulo-secao"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    botoes: { flexDirection: empilhar ? "column" : "row", gap: espaco[3] },
    botao: { ...(empilhar ? { alignSelf: "stretch" as const } : { flex: 1 }), minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[2] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"], textAlign: "center" },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto, textAlign: "center" },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
