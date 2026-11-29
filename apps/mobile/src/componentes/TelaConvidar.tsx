// Convidar aluno (#667, spec docs/design/telas/professor-e-conexoes.md, "Professor: gerar o código"). O professor dá um nome opcional (a etiqueta, só ele vê),
// gera o código e o manda por fora do app: "Copiar" e "Compartilhar". O código aparece UMA vez (a API só guarda o hash). Validade (`expira_texto`, pronto) e uso único vêm da API.
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Pressable, ScrollView, Share, StyleSheet, Text, View } from "react-native";

import { copiarTexto } from "../chat/copiar";
import { codigoSoletrado, ETIQUETA_MAX, gerarConvite, textoParaCompartilhar, type ConviteCriado, type ErroGerar } from "../convites/api";
import { comFoco } from "../tema/foco";
import { CampoTexto } from "./CampoTexto";
import { Faixa } from "./Faixa";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  apiUrl: string;
  professorId: number | null;
  fetchFn?: typeof fetch;
  aoVoltar: () => void;
  /** "Ver convites abertos" (limite de 20): leva à lista de Alunos. */
  aoVerConvites: () => void;
  /** `404` uniforme: a conta não é de professor. A rota leva ao início. */
  aoSemAcesso: () => void;
  /** Troque nos testes. Padrão: área de transferência e folha de compartilhar do sistema. */
  copiar?: (texto: string) => Promise<boolean>;
  compartilhar?: (mensagem: string) => Promise<void>;
};

export const TEXTO_PERDIDA = "Não deu para mostrar o código. Cancele o convite em Alunos e gere outro.";
const DURACAO_COPIADO_MS = 3000;

const compartilharDoSistema = async (mensagem: string) => {
  await Share.share({ message: mensagem }); // fechar a folha não é erro
};

export function TelaConvidar({ apiUrl, professorId, fetchFn, aoVoltar, aoVerConvites, aoSemAcesso, copiar = copiarTexto, compartilhar = compartilharDoSistema }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [nome, setNome] = useState("");
  const [gerando, setGerando] = useState(false);
  const [erro, setErro] = useState<ErroGerar | null>(null);
  const [convite, setConvite] = useState<ConviteCriado | null>(null);
  const [copiado, setCopiado] = useState(false);
  const [falhaAcao, setFalhaAcao] = useState<"copiar" | "compartilhar" | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);
  useEffect(() => () => void (timer.current && clearTimeout(timer.current)), []);

  // Depois do 429 a API recusa até que a hora passe: o botão fica desligado enquanto a faixa está na tela (sair e voltar libera).
  const esperando = erro?.tipo === "muitos_por_hora";

  const gerar = useCallback(async () => {
    if (gerando || esperando || professorId == null) return;
    setErro(null);
    setGerando(true);
    const r = await gerarConvite(professorId, nome, opcoes);
    setGerando(false);
    if (r.ok) return setConvite(r.dados);
    if (r.erro.tipo === "sem_acesso") return aoSemAcesso();
    setErro(r.erro);
  }, [gerando, esperando, professorId, nome, opcoes, aoSemAcesso]);

  const aoCopiar = useCallback(async () => {
    if (!convite) return;
    setFalhaAcao(null);
    const ok = await copiar(convite.codigo);
    if (!ok) return setFalhaAcao("copiar");
    setCopiado(true);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setCopiado(false), DURACAO_COPIADO_MS);
  }, [convite, copiar]);

  const aoCompartilhar = useCallback(async () => {
    if (!convite) return;
    setFalhaAcao(null);
    try {
      await compartilhar(textoParaCompartilhar(convite.codigo, convite.expira_texto));
    } catch {
      setFalhaAcao("compartilhar");
    }
  }, [convite, compartilhar]);

  const outro = () => {
    setConvite(null);
    setNome("");
    setErro(null);
    setCopiado(false);
    setFalhaAcao(null);
  };

  return (
    <ScrollView testID="tela-convidar" contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
      <View style={styles.coluna}>
        <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel="Voltar para Alunos" onPress={aoVoltar} style={comFoco(styles.voltar, styles.foco)}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>Alunos</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.titulo}>
          Convidar aluno
        </Text>

        {!convite && (
          <>
            <Text style={styles.texto}>Gere um código e mande para o aluno. Quando ele digitar e aceitar, vocês ficam conectados.</Text>
            <View>
              <CampoTexto
                testID="campo-nome"
                rotulo="Nome do aluno (opcional)"
                valor={nome}
                aoMudar={(t) => setNome(t.slice(0, ETIQUETA_MAX))}
                aoEnviar={gerar}
                teclaEnter="go"
                placeholder="Ex.: Ana"
                maxLength={ETIQUETA_MAX}
                autoCapitalize="words"
                autoCorrect={false}
                desligado={gerando}
                dica="Só você vê este nome."
              />
              {nome.length >= ETIQUETA_MAX && (
                <Text testID="contador-nome" style={styles.contador}>{`${nome.length}/${ETIQUETA_MAX}`}</Text>
              )}
            </View>
            {erro?.tipo === "rede" && <Faixa tipo="erro" testID="faixa-erro" texto="Sem conexão com a internet. Confira o sinal e tente de novo." />}
            {erro?.tipo === "servidor" && <Faixa tipo="erro" testID="faixa-erro" texto="Não foi possível gerar o código. Tente de novo." />}
            {erro?.tipo === "resposta_perdida" && <Faixa tipo="erro" testID="faixa-perdida" texto={TEXTO_PERDIDA} />}
            {erro?.tipo === "limite_abertos" && (
              <View testID="faixa-limite" style={{ gap: espaco[2] }}>
                <Faixa tipo="info" texto="Você já tem 20 convites abertos. Cancele um que não vai usar e tente de novo." />
                <Pressable testID="ver-convites" accessibilityRole="button" onPress={aoVerConvites} style={comFoco([styles.botao, styles.secundario], styles.foco)}>
                  <Text style={styles.secundarioTexto}>Ver convites abertos</Text>
                </Pressable>
              </View>
            )}
            {erro?.tipo === "muitos_por_hora" && (
              <Faixa tipo="info" testID="faixa-hora" texto={`Você criou muitos convites nesta hora. ${erro.espere ?? "Tente de novo daqui a pouco."}`} />
            )}
            <Pressable
              testID="gerar"
              accessibilityRole="button"
              accessibilityState={{ disabled: gerando || esperando, busy: gerando }}
              disabled={gerando || esperando}
              onPress={gerar}
              style={gerando || esperando ? [styles.botao, styles.desligado] : comFoco([styles.botao, styles.primario], styles.foco)}
            >
              <Text style={gerando || esperando ? styles.desligadoTexto : styles.primarioTexto}>{gerando ? "Gerando..." : "Gerar código"}</Text>
            </Pressable>
          </>
        )}

        {convite && (
          <>
            <View testID="cartao-codigo" style={styles.cartao}>
              <Text style={styles.sobretitulo}>Seu código</Text>
              <Text testID="codigo" accessibilityLabel={`Seu código: ${codigoSoletrado(convite.codigo)}`} style={styles.codigo} selectable>
                {convite.codigo}
              </Text>
              <Text style={styles.rotulo}>{`${convite.expira_texto}.`}</Text>
              <Text style={styles.rotulo}>Serve para uma pessoa só.</Text>
              <View style={styles.acoes}>
                <Pressable testID="copiar" accessibilityRole="button" onPress={aoCopiar} style={comFoco([styles.botao, styles.secundario, styles.acao], styles.foco)}>
                  <Text style={styles.secundarioTexto}>Copiar</Text>
                </Pressable>
                <Pressable testID="compartilhar" accessibilityRole="button" onPress={aoCompartilhar} style={comFoco([styles.botao, styles.primario, styles.acao], styles.foco)}>
                  <Text style={styles.primarioTexto}>Compartilhar</Text>
                </Pressable>
              </View>
            </View>
            {copiado && <Faixa tipo="info" testID="faixa-copiado" texto="Código copiado." />}
            {falhaAcao === "copiar" && <Faixa tipo="erro" testID="faixa-falha" texto="Não foi possível copiar. Anote o código." />}
            {falhaAcao === "compartilhar" && <Faixa tipo="erro" testID="faixa-falha" texto="Não foi possível abrir o compartilhar. Use Copiar." />}
            <Text style={styles.texto}>Anote ou envie agora. O código não aparece de novo.</Text>
            <Text style={styles.texto}>O aluno vê o que você vai ter acesso antes de aceitar.</Text>
            <Pressable testID="gerar-outro" accessibilityRole="button" onPress={outro} style={comFoco([styles.botao, styles.secundario], styles.foco)}>
              <Text style={styles.secundarioTexto}>Gerar outro código</Text>
            </Pressable>
          </>
        )}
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
    contador: { ...fonte.legenda, color: cor["texto-2"], textAlign: "right" },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2] },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"], textTransform: "uppercase" },
    codigo: { ...fonte["numero-heroi"], fontSize: 56, lineHeight: 60, color: cor.texto },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    acoes: { flexDirection: "row", gap: espaco[3], marginTop: espaco[2] },
    acao: { flex: 1 },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto },
    desligado: { backgroundColor: cor["superficie-2"] },
    desligadoTexto: { ...fonte.botao, color: cor["texto-desligado"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
