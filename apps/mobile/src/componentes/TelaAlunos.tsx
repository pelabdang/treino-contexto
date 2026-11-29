// Alunos do professor (#666, spec docs/design/telas/professor-e-conexoes.md, "Professor: lista de alunos"): convites abertos (etiqueta, validade e
// "Cancelar convite"), alunos conectados em ordem alfabética e "Desfazer conexão". Tocar no aluno NÃO abre ficha (Meta 16): a linha não é link.
// Convites abertos não têm "Copiar": a API só mostra o código ao gerar. O app não calcula nada: validade (`expira_texto`), "último treino" (sempre preenchido pela API, inclusive "Sem treino nos últimos 14 dias"), "Conectado desde ..." (`conectado_texto`) e os estados vêm da API.
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { cancelarConvite, desfazerConexao, iniciais, listarAlunos, listarConvitesAbertos, porNome, type Aluno, type Convite } from "../alunos/api";
import { comFoco } from "../tema/foco";
import { DialogoConfirmar } from "./DialogoConfirmar";
import { EsqueletoPendentes } from "./Esqueleto";
import { Faixa } from "./Faixa";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  apiUrl: string;
  professorId: number | null;
  fetchFn?: typeof fetch;
  /** Muda quando a tela volta ao foco: busca de novo. */
  atualizar?: unknown;
  /** Abre "Convidar aluno" (#667). Sem ele, o botão não aparece. */
  aoConvidar?: () => void;
};

type Estado = { tipo: "carregando" } | { tipo: "ok"; alunos: Aluno[]; convites: Convite[] } | { tipo: "erro"; rede: boolean };
type Pedido = { tipo: "convite"; convite: Convite } | { tipo: "aluno"; aluno: Aluno };
type Aviso = { tipo: "info" | "erro"; texto: string };

export function TelaAlunos({ apiUrl, professorId, fetchFn, atualizar = 0, aoConvidar }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [estado, setEstado] = useState<Estado>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  const [pedido, setPedido] = useState<Pedido | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [aviso, setAviso] = useState<Aviso | null>(null);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);

  useEffect(() => {
    if (professorId == null) return;
    let vivo = true;
    Promise.all([listarAlunos(professorId, opcoes), listarConvitesAbertos(professorId, opcoes)]).then(([a, c]) => {
      if (!vivo) return;
      if (!a.ok || !c.ok) {
        const rede = (!a.ok && a.erro.tipo === "rede") || (!c.ok && c.erro.tipo === "rede");
        // Em uma atualização, a tela de antes fica: só o carregamento inicial vira tela de erro.
        return setEstado((e) => (e.tipo === "ok" ? e : { tipo: "erro", rede }));
      }
      setEstado({ tipo: "ok", alunos: porNome(a.dados), convites: c.dados.filter((x) => x.estado === "aberto") });
    });
    return () => {
      vivo = false;
    };
  }, [professorId, opcoes, tentativa, atualizar]);

  const tentarDeNovo = useCallback(() => {
    setEstado({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  }, []);

  const confirmar = useCallback(async () => {
    if (!pedido || professorId == null || ocupado) return;
    setOcupado(true);
    const r = pedido.tipo === "convite" ? await cancelarConvite(professorId, pedido.convite.convite_id, opcoes) : await desfazerConexao(professorId, pedido.aluno.atleta_id, opcoes);
    setOcupado(false);
    const feito = pedido;
    setPedido(null);
    const jaNaoExiste = !r.ok && (r.erro.tipo === "nao_encontrado" || (r.erro.tipo === "http" && r.erro.status === 409));
    if (r.ok) {
      setEstado((e) =>
        e.tipo !== "ok"
          ? e
          : feito.tipo === "convite"
            ? { ...e, convites: e.convites.filter((c) => c.convite_id !== feito.convite.convite_id) }
            : { ...e, alunos: e.alunos.filter((a) => a.atleta_id !== feito.aluno.atleta_id) },
      );
      setAviso({ tipo: "info", texto: feito.tipo === "convite" ? "Convite cancelado." : `Conexão com ${feito.aluno.nome} desfeita.` });
    } else if (jaNaoExiste) {
      // Mudou por outro lado (outro aparelho, o aluno aceitou ou desfez): mostra a lista de agora.
      setAviso({ tipo: "info", texto: feito.tipo === "convite" ? "Este convite já não estava aberto. A lista foi atualizada." : "Esta conexão já não existia. A lista foi atualizada." });
      setTentativa((n) => n + 1);
    } else {
      const acao = feito.tipo === "convite" ? "cancelar o convite" : "desfazer a conexão";
      setAviso({ tipo: "erro", texto: r.erro.tipo === "rede" ? `Não foi possível ${acao}. Tente de novo.` : "Algo deu errado do nosso lado. Tente de novo mais tarde." });
    }
  }, [pedido, professorId, ocupado, opcoes]);

  const dados = estado.tipo === "ok" ? estado : null;
  const semAlunos = dados && dados.alunos.length === 0;

  return (
    <ScrollView testID="tela-alunos" contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <View style={styles.cabeca}>
          <Text accessibilityRole="header" style={styles.titulo}>
            Alunos
          </Text>
          {aoConvidar && (
            <Pressable testID="convidar" accessibilityRole="button" accessibilityLabel="Convidar aluno" onPress={aoConvidar} style={comFoco([styles.botao, styles.primario], styles.foco)}>
              <Text style={styles.primarioTexto}>+ Convidar</Text>
            </Pressable>
          )}
        </View>

        {aviso && <Faixa tipo={aviso.tipo} testID="faixa-aviso" texto={aviso.texto} />}

        {estado.tipo === "carregando" && (
          <View>
            <Text accessibilityLiveRegion="polite" style={styles.texto}>
              Carregando seus alunos...
            </Text>
            <EsqueletoPendentes />
          </View>
        )}

        {estado.tipo === "erro" && (
          <View testID="estado-erro" style={styles.estado}>
            <MaterialIcons name="error-outline" size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
            <Text accessibilityRole="alert" style={[styles.texto, { textAlign: "center" }]}>
              {estado.rede ? "Não foi possível falar com o servidor" : "Não foi possível carregar. Tente de novo mais tarde."}
            </Text>
            <Pressable testID="tentar-de-novo" accessibilityRole="button" onPress={tentarDeNovo} style={comFoco([styles.botao, styles.primario, { alignSelf: "stretch" }], styles.foco)}>
              <Text style={styles.primarioTexto}>Tentar de novo</Text>
            </Pressable>
          </View>
        )}

        {dados && dados.convites.length > 0 && (
          <View testID="convites-abertos" style={{ gap: espaco[2] }}>
            <Text accessibilityRole="header" style={styles.sobretitulo}>
              Convites abertos
            </Text>
            <View style={styles.cartao}>
              {dados.convites.map((c, i) => (
                <View key={c.convite_id} testID={`convite-${c.convite_id}`} style={[styles.convite, i > 0 && styles.divisoria]}>
                  <View>
                    <Text style={styles.nome}>{c.etiqueta?.trim() || "Sem nome"}</Text>
                    {c.expira_texto ? <Text style={styles.legenda}>{c.expira_texto}</Text> : null}
                  </View>
                  <Pressable
                    testID={`cancelar-convite-${c.convite_id}`}
                    accessibilityRole="button"
                    accessibilityLabel={`Cancelar convite ${c.etiqueta?.trim() || "sem nome"}`}
                    onPress={() => setPedido({ tipo: "convite", convite: c })}
                    style={comFoco([styles.botao, styles.secundario], styles.foco)}
                  >
                    <Text style={styles.secundarioTexto}>Cancelar convite</Text>
                  </Pressable>
                </View>
              ))}
            </View>
          </View>
        )}

        {semAlunos && (
          <View testID="estado-vazio" style={styles.estado}>
            <MaterialIcons name="group" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
            <Text accessibilityRole="header" style={styles.estadoTitulo}>
              Você ainda não tem alunos conectados.
            </Text>
            {aoConvidar && <Text style={[styles.texto, { textAlign: "center" }]}>Gere um código e mande para o primeiro aluno.</Text>}
          </View>
        )}

        {dados && dados.alunos.length > 0 && (
          <View style={{ gap: espaco[2] }}>
            <Text accessibilityRole="header" style={styles.sobretitulo}>{`Alunos · ${dados.alunos.length}`}</Text>
            <View style={styles.cartao}>
              {dados.alunos.map((a, i) => (
                <View key={a.atleta_id} testID={`aluno-${a.atleta_id}`} style={[styles.aluno, i > 0 && styles.divisoria]}>
                  <View accessible accessibilityLabel={a.ultimo_treino_texto ? `${a.nome}. ${a.ultimo_treino_texto}` : a.nome} style={styles.alunoTexto}>
                    <View style={styles.iniciais}>
                      <Text style={styles.iniciaisTexto}>{iniciais(a.nome)}</Text>
                    </View>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.nome}>{a.nome}</Text>
                      {a.ultimo_treino_texto ? <Text style={styles.legenda}>{a.ultimo_treino_texto}</Text> : null}
                      {a.conectado_texto ? <Text style={styles.legenda}>{a.conectado_texto}</Text> : null}
                    </View>
                  </View>
                  <Pressable
                    testID={`desfazer-${a.atleta_id}`}
                    accessibilityRole="button"
                    accessibilityLabel={`Desfazer conexão com ${a.nome}`}
                    onPress={() => setPedido({ tipo: "aluno", aluno: a })}
                    style={comFoco(styles.desfazer, styles.foco)}
                  >
                    <Text style={styles.secundarioTexto}>Desfazer</Text>
                  </Pressable>
                </View>
              ))}
            </View>
          </View>
        )}
      </View>

      <DialogoConfirmar
        visivel={pedido !== null}
        titulo={pedido?.tipo === "convite" ? "Cancelar este convite?" : "Desfazer a conexão?"}
        texto={
          pedido?.tipo === "convite"
            ? "Cancelar este convite? O código deixa de valer."
            : pedido?.tipo === "aluno"
              ? `Você deixa de ver os treinos de ${pedido.aluno.nome}. Para voltar a ver, a pessoa precisa aceitar um código novo.`
              : ""
        }
        rotuloManter={pedido?.tipo === "convite" ? "Manter convite" : "Manter conexão"}
        rotuloConfirmar={pedido?.tipo === "convite" ? "Cancelar convite" : "Desfazer conexão"}
        aoManter={() => !ocupado && setPedido(null)}
        aoConfirmar={confirmar}
      />
    </ScrollView>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignItems: "center" },
    coluna: { width: "100%", maxWidth: larguraConteudoMax, gap: espaco[3] },
    cabeca: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: espaco[3] },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    sobretitulo: { ...fonte.rotulo, color: cor["texto-2"], textTransform: "uppercase" },
    estado: { alignItems: "center", gap: espaco[3], paddingVertical: espaco[5] },
    estadoTitulo: { ...fonte["titulo-secao"], color: cor.texto, textAlign: "center" },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, overflow: "hidden" },
    divisoria: { borderTopWidth: borda.fina, borderTopColor: cor.borda },
    convite: { padding: espaco[4], gap: espaco[2] },
    aluno: { minHeight: 56, flexDirection: "row", alignItems: "center", gap: espaco[2], paddingLeft: espaco[4], paddingVertical: espaco[2] },
    alunoTexto: { flex: 1, flexDirection: "row", alignItems: "center", gap: espaco[3] },
    iniciais: { width: 40, height: 40, borderRadius: raio.bloco, backgroundColor: cor["superficie-2"], alignItems: "center", justifyContent: "center" },
    iniciaisTexto: { ...fonte["corpo-forte"], color: cor.texto },
    nome: { ...fonte["corpo-forte"], color: cor.texto },
    legenda: { ...fonte.rotulo, color: cor["texto-2"] },
    desfazer: { minHeight: tamanho.botaoAltura, minWidth: tamanho.botaoAltura, paddingHorizontal: espaco[3], marginRight: espaco[3], alignItems: "center", justifyContent: "center", borderRadius: raio.botao, borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
