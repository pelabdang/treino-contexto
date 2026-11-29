// Quem convidou, termo e aceite (#664, spec docs/design/telas/professor-e-conexoes.md, "Atleta: quem convidou, termo e aceite"). Substitui a tela
// do termo do #503: o texto e as duas listas (`escopo.ve` e `escopo.nao_ve`) vêm da API, o app não decide permissão nem resume o termo. "Li e
// concordo" não vem marcado e liga "Aceitar e conectar", que cria a conexão e grava o consentimento (a versão lida) numa chamada só.
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { aceitarConvite, consultarConvite, type ConsultaConvite, type Escopo, type MotivoErro } from "../conexoes/api";
import { comFoco } from "../tema/foco";
import { Faixa } from "./Faixa";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  apiUrl: string;
  atletaId: number;
  fetchFn?: typeof fetch;
  codigo: string;
  consulta: ConsultaConvite;
  aoVoltar: () => void;
  /** Conexão criada: a rota leva à lista de conexões com a faixa "Você está conectado a ...". */
  aoConectar: (nome: string) => void;
  /** `404`: o código venceu, foi usado ou cancelado entre a consulta e o aceite. Volta ao campo. */
  aoVencer: () => void;
  /** `409 ja_conectado`: o código não foi gasto. */
  aoJaConectado: (nome: string) => void;
};

export const TEXTO_PROVISORIO = "Este texto ainda não foi revisto por quem entende de lei e vale só para o piloto.";
const TEXTO_DESFAZER = "Você pode desfazer a conexão quando quiser, em Conexões.";

export function TelaAceitar({ apiUrl, atletaId, fetchFn, codigo, consulta, aoVoltar, aoConectar, aoVencer, aoJaConectado }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [atual, setAtual] = useState(consulta);
  const [marcado, setMarcado] = useState(false);
  const [conectando, setConectando] = useState(false);
  const [aviso, setAviso] = useState<"mudou" | MotivoErro["tipo"] | null>(null);
  const [espere, setEspere] = useState<string | undefined>();
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);
  const nome = atual.professor.nome;
  const pode = marcado && !conectando;

  const aceitar = useCallback(async () => {
    if (!pode) return;
    setAviso(null);
    setConectando(true);
    const r = await aceitarConvite(atletaId, codigo, atual.termo.versao, opcoes);
    if (r.ok) {
      setConectando(false);
      return aoConectar(nome);
    }
    const e = r.erro;
    if (e.tipo === "convite_invalido") return aoVencer();
    if (e.tipo === "ja_conectado") return aoJaConectado(nome);
    if (e.tipo === "termo_desatualizado") {
      // O termo mudou enquanto lia: busca o novo (a consulta não gasta o código), desmarca e pede a leitura de novo.
      const nova = await consultarConvite(atletaId, codigo, opcoes);
      setConectando(false);
      setMarcado(false);
      if (nova.ok) {
        setAtual(nova.dados);
        return setAviso("mudou");
      }
      if (nova.erro.tipo === "convite_invalido") return aoVencer();
      setEspere(nova.erro.tipo === "muitas_tentativas" ? nova.erro.espere : undefined);
      return setAviso(nova.erro.tipo);
    }
    setConectando(false);
    setEspere(e.tipo === "muitas_tentativas" ? e.espere : undefined);
    setAviso(e.tipo);
  }, [pode, atletaId, codigo, atual, opcoes, nome, aoConectar, aoVencer, aoJaConectado]);

  return (
    <ScrollView testID="tela-aceitar" contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel="Voltar" onPress={aoVoltar} style={comFoco(styles.voltar, styles.foco)}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>Voltar</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.titulo}>
          Conectar com seu professor
        </Text>

        {atual.termo.provisorio && (
          <View testID="faixa-provisorio" accessible accessibilityRole="alert" style={styles.provisorio}>
            <MaterialIcons name="warning-amber" size={tamanho.iconeGrande} color={tema.cor.alerta} accessible={false} />
            <View style={{ flex: 1 }}>
              <Text style={styles.provisorioTitulo}>Texto provisório</Text>
              <Text style={styles.provisorioTexto}>{TEXTO_PROVISORIO}</Text>
            </View>
          </View>
        )}

        <Text accessibilityRole="header" style={styles.secao}>
          {nome} quer acompanhar seus treinos.
        </Text>

        <View testID="escopo" style={styles.cartao}>
          <Lista id="ve" titulo="O que ele vai ver" icone="visibility" marca="check" linhas={atual.termo.escopo.ve} styles={styles} tema={tema} />
          <View style={styles.divisoria} />
          <Lista id="nao-ve" titulo="O que ele NÃO vai ver" icone="visibility-off" marca="close" linhas={atual.termo.escopo.nao_ve} styles={styles} tema={tema} />
        </View>

        {/* O texto vem inteiro da API, sem cortar nem recolher; cada quebra de linha vira um parágrafo. */}
        <View testID="texto-termo" style={{ gap: espaco[3] }}>
          {atual.termo.texto
            .split(/\r?\n+/)
            .filter((p) => p.trim())
            .map((p, i) => (
              <Text key={i} style={styles.corpo}>
                {p}
              </Text>
            ))}
        </View>

        <Pressable
          testID="li-e-concordo"
          accessibilityRole="checkbox"
          accessibilityState={{ checked: marcado, disabled: conectando }}
          disabled={conectando}
          onPress={() => setMarcado((m) => !m)}
          style={comFoco(styles.caixa, styles.foco)}
        >
          <MaterialIcons name={marcado ? "check-box" : "check-box-outline-blank"} size={tamanho.iconeGrande} color={marcado ? tema.cor.link : tema.cor["borda-forte"]} accessible={false} />
          <Text style={styles.caixaTexto}>Li e concordo</Text>
        </Pressable>

        {/* Junto do botão, onde o olho está depois do toque: o termo novo está acima, e a faixa avisa que precisa reler. */}
        {aviso === "mudou" && <Faixa tipo="info" testID="faixa-mudou" texto="O texto do termo mudou. Leia de novo antes de aceitar." />}
        {aviso === "rede" && <Faixa tipo="erro" testID="faixa-erro" texto="Não foi possível conectar. Tente de novo." />}
        {aviso === "servidor" && <Faixa tipo="erro" testID="faixa-erro" texto="Algo deu errado do nosso lado. Tente de novo mais tarde." />}
        {aviso === "muitas_tentativas" && <Faixa tipo="info" testID="faixa-erro" texto={`Muitas tentativas. ${espere ?? "Tente de novo em alguns minutos."}`} />}

        <Pressable
          testID="aceitar-e-conectar"
          accessibilityRole="button"
          accessibilityState={{ disabled: !pode, busy: conectando }}
          disabled={!pode}
          onPress={aceitar}
          style={pode ? comFoco([styles.botao, styles.primario], styles.foco) : [styles.botao, styles.desligado]}
        >
          <Text style={pode ? styles.primarioTexto : styles.desligadoTexto}>{conectando ? "Conectando..." : "Aceitar e conectar"}</Text>
        </Pressable>
        <Text style={styles.rodape}>{TEXTO_DESFAZER}</Text>
      </View>
    </ScrollView>
  );
}

type Estilos = ReturnType<typeof criarEstilos>;

function Lista({ id, titulo, icone, marca, linhas, styles, tema }: { id: string; titulo: string; icone: "visibility" | "visibility-off"; marca: "check" | "close"; linhas: Escopo["ve"]; styles: Estilos; tema: Tema }) {
  return (
    <View testID={`escopo-${id}`} style={{ gap: espaco[2] }}>
      <View style={styles.listaTitulo}>
        <MaterialIcons name={icone} size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
        <Text accessibilityRole="header" style={styles.rotulo}>
          {titulo}
        </Text>
      </View>
      {linhas.map((t, i) => (
        <View key={i} style={styles.linha}>
          {/* A marca é ícone, não só cor; o leitor de tela lê a frase e o título da lista diz se é "vê" ou "não vê". */}
          <MaterialIcons name={marca} size={tamanho.iconeMedio} color={marca === "check" ? tema.cor.link : tema.cor["texto-2"]} accessible={false} />
          <Text style={styles.corpo}>{t}</Text>
        </View>
      ))}
    </View>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignItems: "center" },
    coluna: { width: "100%", maxWidth: larguraConteudoMax, gap: espaco[3] },
    voltar: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", gap: espaco[1], alignSelf: "flex-start" },
    voltarTexto: { ...fonte.botao, color: cor.link },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    secao: { ...fonte["titulo-secao"], color: cor.texto },
    corpo: { ...fonte.corpo, color: cor.texto, flex: 1 },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    rodape: { ...fonte.rotulo, color: cor["texto-2"] },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[3] },
    divisoria: { borderTopWidth: borda.fina, borderTopColor: cor.borda },
    listaTitulo: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    linha: { flexDirection: "row", alignItems: "flex-start", gap: espaco[2] },
    provisorio: { flexDirection: "row", gap: espaco[2], padding: espaco[3], borderRadius: raio.bloco, borderWidth: borda.fina, borderColor: cor.alerta, backgroundColor: cor["alerta-suave"] },
    provisorioTitulo: { ...fonte["corpo-forte"], color: cor.alerta },
    provisorioTexto: { ...fonte.corpo, color: cor.alerta },
    caixa: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", gap: espaco[2] },
    caixaTexto: { ...fonte.corpo, color: cor.texto, flex: 1 },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    desligado: { backgroundColor: cor["superficie-2"] },
    desligadoTexto: { ...fonte.botao, color: cor["texto-desligado"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
