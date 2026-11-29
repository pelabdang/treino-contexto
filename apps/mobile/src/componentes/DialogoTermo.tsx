// "O que ele vê" (spec docs/design/telas/professor-e-conexoes.md, "Atleta: lista de conexões"): as duas listas (vê / não vê) e o texto do termo,
// com a versão, tudo como a API entrega. O app não decide permissão nem resume o termo. Fecha com "Fechar" ou Esc; o foco entra no título.
import { MaterialIcons } from "@expo/vector-icons";
import { type ComponentRef, useEffect, useMemo, useRef } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from "react-native";

import type { TermoAtual } from "../conexoes/lista";
import { FOCAVEL, focar } from "../navegacao/foco";
import { comFoco } from "../tema/foco";
import { borda, espaco, fonte, larguraMargemGrande, raio, tamanho, useTema, type Tema } from "../tema";

type Estado = { tipo: "carregando" } | { tipo: "ok"; termo: TermoAtual } | { tipo: "erro" };
/** `versaoAceita`: a versão que o atleta aceitou (da lista de conexões). O texto e as listas são os do termo que a API entrega hoje. */
type Props = { visivel: boolean; nome: string; versaoAceita?: string | null; estado: Estado; aoFechar: () => void; aoTentar: () => void };

export function DialogoTermo({ visivel, nome, versaoAceita, estado, aoFechar, aoTentar }: Props) {
  const tema = useTema();
  const computador = useWindowDimensions().width >= larguraMargemGrande;
  const styles = useMemo(() => criarEstilos(tema, computador), [tema, computador]);
  const cabeca = useRef<ComponentRef<typeof Text>>(null);
  useEffect(() => {
    if (!visivel) return;
    const t = setTimeout(() => focar(cabeca.current), 0);
    return () => clearTimeout(t);
  }, [visivel]);
  const titulo = `O que ${nome} vê`;
  return (
    <Modal visible={visivel} transparent animationType="none" onRequestClose={aoFechar} accessibilityViewIsModal>
      <View style={styles.fundo}>
        <View role="dialog" aria-modal aria-label={titulo} testID="dialogo-termo" style={styles.caixa}>
          <Text ref={cabeca} {...FOCAVEL} accessibilityRole="header" style={styles.titulo}>
            {titulo}
          </Text>
          <ScrollView style={{ flexShrink: 1, minHeight: 160 }} contentContainerStyle={{ gap: espaco[3] }}>
            {estado.tipo === "carregando" && (
              <Text accessibilityLiveRegion="polite" style={styles.texto}>
                Carregando...
              </Text>
            )}
            {estado.tipo === "erro" && (
              <View testID="termo-erro" style={{ gap: espaco[2] }}>
                <Text accessibilityRole="alert" style={styles.texto}>
                  Não foi possível carregar. Tente de novo.
                </Text>
                <Pressable testID="termo-tentar" accessibilityRole="button" onPress={aoTentar} style={comFoco([styles.botao, styles.secundario], styles.foco)}>
                  <Text style={styles.secundarioTexto}>Tentar de novo</Text>
                </Pressable>
              </View>
            )}
            {estado.tipo === "ok" && (
              <>
                {estado.termo.escopo && (
                  <View testID="termo-escopo" style={{ gap: espaco[3] }}>
                    <Lista titulo="O que ele vê" icone="visibility" marca="check" linhas={estado.termo.escopo.ve} styles={styles} tema={tema} />
                    <Lista titulo="O que ele NÃO vê" icone="visibility-off" marca="close" linhas={estado.termo.escopo.nao_ve} styles={styles} tema={tema} />
                  </View>
                )}
                <Text accessibilityRole="header" style={styles.subtitulo}>
                  Termo que você aceitou
                </Text>
                <Text testID="termo-versao" style={styles.rotulo}>{`Versão ${versaoAceita ?? estado.termo.versao}`}</Text>
                {versaoAceita && versaoAceita !== estado.termo.versao && (
                  <Text testID="termo-versao-atual" style={styles.rotulo}>{`O texto abaixo é o da versão atual, ${estado.termo.versao}.`}</Text>
                )}
                <View testID="termo-texto" style={{ gap: espaco[3] }}>
                  {estado.termo.texto
                    .split(/\r?\n+/)
                    .filter((p) => p.trim())
                    .map((p, i) => (
                      <Text key={i} style={styles.corpo}>
                        {p}
                      </Text>
                    ))}
                </View>
              </>
            )}
          </ScrollView>
          <Pressable testID="fechar-termo" accessibilityRole="button" onPress={aoFechar} style={comFoco([styles.botao, styles.primario], styles.foco)}>
            <Text style={styles.primarioTexto}>Fechar</Text>
          </Pressable>
        </View>
      </View>
    </Modal>
  );
}

type Estilos = ReturnType<typeof criarEstilos>;

function Lista({ titulo, icone, marca, linhas, styles, tema }: { titulo: string; icone: "visibility" | "visibility-off"; marca: "check" | "close"; linhas: string[]; styles: Estilos; tema: Tema }) {
  return (
    <View style={{ gap: espaco[2] }}>
      <View style={styles.listaTitulo}>
        <MaterialIcons name={icone} size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
        <Text accessibilityRole="header" style={styles.rotulo}>
          {titulo}
        </Text>
      </View>
      {linhas.map((t, i) => (
        <View key={i} style={styles.linha}>
          <MaterialIcons name={marca} size={tamanho.iconeMedio} color={marca === "check" ? tema.cor.link : tema.cor["texto-2"]} accessible={false} />
          <Text style={styles.corpo}>{t}</Text>
        </View>
      ))}
    </View>
  );
}

function criarEstilos({ cor }: Tema, computador: boolean) {
  return StyleSheet.create({
    fundo: { flex: 1, backgroundColor: "rgba(0,0,0,0.5)", justifyContent: computador ? "center" : "flex-end", alignItems: "center" },
    caixa: {
      width: "100%",
      maxWidth: 480,
      maxHeight: "90%",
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
    corpo: { ...fonte.corpo, color: cor.texto, flex: 1 },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    subtitulo: { ...fonte["corpo-forte"], color: cor.texto },
    listaTitulo: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    linha: { flexDirection: "row", alignItems: "flex-start", gap: espaco[2] },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
