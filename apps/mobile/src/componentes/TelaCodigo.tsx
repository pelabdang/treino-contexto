// "Tenho um código" (#664, spec docs/design/telas/professor-e-conexoes.md, "Atleta: digitar o código"). O atleta digita o código que o professor
// mandou; "Continuar" só CONSULTA (não conecta, não consome) e abre a tela do aceite. Todo erro de código tem uma mensagem só (a API responde
// 404 uniforme), para a tela não ensinar a adivinhar. O app não conta tentativas nem calcula espera: o `429` traz o texto pronto.
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { codigoCompleto, consultarConvite, formatarCodigo, normalizarCodigo, type ConsultaConvite, type MotivoErro } from "../conexoes/api";
import type { Aviso } from "../conexoes/passagem";
import { comFoco } from "../tema/foco";
import { CampoTexto } from "./CampoTexto";
import { Faixa } from "./Faixa";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  papel: "atleta" | "professor";
  apiUrl: string;
  atletaId: number;
  fetchFn?: typeof fetch;
  /** Aviso vindo do aceite (código que venceu no meio do caminho, ou já conectado). */
  aviso?: Aviso | null;
  aoVoltar: () => void;
  /** Consulta deu certo: guarda o código e a resposta e abre o aceite. */
  aoContinuar: (codigo: string, consulta: ConsultaConvite) => void;
  aoVerConexoes: () => void;
};

export const TEXTO_CODIGO_INVALIDO = "Código não encontrado ou não vale mais. Peça um novo ao seu professor.";
export const TEXTO_CODIGO_VENCEU = "Este código não vale mais. Peça um novo ao seu professor.";
export const TEXTO_PROFESSOR = "Esta conta é de professor. Para conectar como atleta, entre com outra conta.";
const TEXTO_ESPERA_PADRAO = "Tente de novo em alguns minutos.";

export function TelaCodigo({ papel, apiUrl, atletaId, fetchFn, aviso = null, aoVoltar, aoContinuar, aoVerConexoes }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [texto, setTexto] = useState("");
  const [consultando, setConsultando] = useState(false);
  const [erro, setErro] = useState<MotivoErro | null>(null);
  const [jaConectado, setJaConectado] = useState<string | null>(aviso?.tipo === "ja_conectado" ? aviso.nome : null);
  const [venceu, setVenceu] = useState(aviso?.tipo === "venceu");
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);

  // Depois de um 429 a API recusa até o código certo: o botão fica desligado enquanto a faixa de espera está na tela (sair e voltar libera).
  const esperando = erro?.tipo === "muitas_tentativas";
  const pronto = codigoCompleto(texto) && !consultando && !esperando;

  const continuar = useCallback(async () => {
    if (!pronto) return;
    const codigo = normalizarCodigo(texto);
    setErro(null);
    setJaConectado(null);
    setVenceu(false);
    setConsultando(true);
    const r = await consultarConvite(atletaId, codigo, opcoes);
    setConsultando(false);
    if (r.ok) return aoContinuar(codigo, r.dados);
    setErro(r.erro);
  }, [pronto, texto, atletaId, opcoes, aoContinuar]);

  const voltar = (
    <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel="Voltar para Conexões" onPress={aoVoltar} style={comFoco(styles.voltar, styles.foco)}>
      <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
      <Text style={styles.voltarTexto}>Conexões</Text>
    </Pressable>
  );

  if (papel === "professor") {
    return (
      <ScrollView testID="tela-codigo" contentContainerStyle={styles.container}>
        <View style={styles.coluna}>
          {voltar}
          <View testID="codigo-professor" style={styles.estado}>
            <MaterialIcons name="info-outline" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
            <Text style={[styles.texto, { textAlign: "center" }]}>{TEXTO_PROFESSOR}</Text>
          </View>
        </View>
      </ScrollView>
    );
  }

  return (
    <ScrollView testID="tela-codigo" contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
      <View style={styles.coluna}>
        {voltar}
        <Text accessibilityRole="header" style={styles.titulo}>
          Tenho um código
        </Text>
        <Text style={styles.texto}>Digite o código que seu professor mandou.</Text>
        <CampoTexto
          testID="campo-codigo"
          rotulo="Código"
          valor={formatarCodigo(normalizarCodigo(texto))}
          aoMudar={(t) => {
            setTexto(normalizarCodigo(t));
            setErro((e) => (e?.tipo === "muitas_tentativas" ? e : null));
          }}
          aoEnviar={continuar}
          teclaEnter="go"
          placeholder="Ex.: K7M2-9QXD"
          autoCapitalize="characters"
          autoComplete="off"
          autoCorrect={false}
          keyboardType="default"
          desligado={consultando}
          grande
        />
        {venceu && <Faixa tipo="erro" testID="faixa-venceu" texto={TEXTO_CODIGO_VENCEU} />}
        {erro?.tipo === "convite_invalido" && <Faixa tipo="erro" testID="faixa-invalido" texto={TEXTO_CODIGO_INVALIDO} />}
        {erro?.tipo === "muitas_tentativas" && <Faixa tipo="info" testID="faixa-muitas" texto={`Muitas tentativas. ${erro.espere ?? TEXTO_ESPERA_PADRAO}`} />}
        {erro?.tipo === "rede" && <Faixa tipo="erro" testID="faixa-rede" texto="Não foi possível falar com o servidor. Tente de novo." />}
        {(erro?.tipo === "servidor" || erro?.tipo === "termo_desatualizado") && (
          <Faixa tipo="erro" testID="faixa-servidor" texto="Algo deu errado do nosso lado. Tente de novo mais tarde." />
        )}
        {(erro?.tipo === "ja_conectado" || jaConectado !== null) && (
          <View testID="faixa-ja-conectado" style={{ gap: espaco[2] }}>
            <Faixa tipo="info" texto={jaConectado ? `Você já está conectado a ${jaConectado}.` : "Você já está conectado a este professor."} />
            <Pressable testID="ver-conexoes" accessibilityRole="button" onPress={aoVerConexoes} style={comFoco([styles.botao, styles.secundario], styles.foco)}>
              <Text style={styles.secundarioTexto}>Ver conexões</Text>
            </Pressable>
          </View>
        )}
        <Pressable
          testID="continuar"
          accessibilityRole="button"
          accessibilityState={{ disabled: !pronto, busy: consultando }}
          disabled={!pronto}
          onPress={continuar}
          style={pronto ? comFoco([styles.botao, styles.primario], styles.foco) : [styles.botao, styles.desligado]}
        >
          <Text style={pronto ? styles.primarioTexto : styles.desligadoTexto}>{consultando ? "Verificando..." : "Continuar"}</Text>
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
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    estado: { alignItems: "center", gap: espaco[3], paddingVertical: espaco[5] },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"] },
    secundarioTexto: { ...fonte.botao, color: cor.link },
    desligado: { backgroundColor: cor["superficie-2"] },
    desligadoTexto: { ...fonte.botao, color: cor["texto-desligado"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
