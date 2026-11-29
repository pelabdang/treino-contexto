// Conexões do atleta (#665, spec docs/design/telas/professor-e-conexoes.md, "Atleta: lista de conexões"): um cartão por professor, em ordem de nome
// (a API ordena), com "O que ele vê" e "Desfazer", e "Tenho um código" para somar outro professor. Desfazer apaga a conexão, sem aviso ao outro lado.
// O app não decide nada de permissão: o estado de cada cartão e as listas "vê / não vê" vêm da API.
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { buscarConexoes, buscarTermoAtual, cartoes, desconectar, type TermoAtual, type Vinculo } from "../conexoes/lista";
import type { Aviso } from "../conexoes/passagem";
import { comFoco } from "../tema/foco";
import { DialogoConfirmar } from "./DialogoConfirmar";
import { DialogoTermo } from "./DialogoTermo";
import { EsqueletoPendentes } from "./Esqueleto";
import { Faixa } from "./Faixa";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  apiUrl: string;
  atletaId: number;
  fetchFn?: typeof fetch;
  aviso?: Aviso | null;
  /** Muda quando a tela volta ao foco: busca de novo. */
  atualizar?: unknown;
  aoVoltar: () => void;
  aoTerCodigo: () => void;
};

type Estado = { tipo: "carregando" } | { tipo: "ok"; vinculos: Vinculo[] } | { tipo: "erro"; rede: boolean };
type TermoEstado = { tipo: "carregando" } | { tipo: "ok"; termo: TermoAtual } | { tipo: "erro" };

export const TEXTO_VAZIO = "Você ainda não está conectado a nenhum professor.";
export const TEXTO_VAZIO_DICA = "Seu professor gera um código no app. Quando tiver, toque em Tenho um código.";
const DICA_NOVO_CODIGO = "Peça um código novo ao professor e toque em Tenho um código para conectar.";

export function TelaConexoes({ apiUrl, atletaId, fetchFn, aviso = null, atualizar = 0, aoVoltar, aoTerCodigo }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [estado, setEstado] = useState<Estado>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  const [desfazendo, setDesfazendo] = useState<Vinculo | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [resultado, setResultado] = useState<{ tipo: "info" | "erro"; texto: string } | null>(null);
  const [vendo, setVendo] = useState<Vinculo | null>(null);
  const [termo, setTermo] = useState<TermoEstado>({ tipo: "carregando" });
  const [tentativaTermo, setTentativaTermo] = useState(0);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);

  useEffect(() => {
    let vivo = true;
    buscarConexoes(atletaId, opcoes).then((r) => {
      if (!vivo) return;
      if (r.ok) return setEstado({ tipo: "ok", vinculos: cartoes(r.dados.professores) });
      // Em uma atualização, a lista de antes fica: só o carregamento inicial vira tela de erro.
      setEstado((e) => (e.tipo === "ok" ? e : { tipo: "erro", rede: r.erro.tipo === "rede" }));
    });
    return () => {
      vivo = false;
    };
  }, [atletaId, opcoes, tentativa, atualizar]);

  useEffect(() => {
    if (!vendo) return;
    let vivo = true;
    setTermo({ tipo: "carregando" });
    buscarTermoAtual(opcoes).then((r) => vivo && setTermo(r.ok ? { tipo: "ok", termo: r.dados } : { tipo: "erro" }));
    return () => {
      vivo = false;
    };
  }, [vendo, opcoes, tentativaTermo]);

  const tentarDeNovo = useCallback(() => {
    setEstado({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  }, []);

  const desfazer = useCallback(async () => {
    if (!desfazendo || ocupado) return;
    setOcupado(true);
    const r = await desconectar(atletaId, desfazendo.professor_id, opcoes);
    setOcupado(false);
    const feito = desfazendo;
    setDesfazendo(null);
    if (r.ok) {
      setEstado((e) => (e.tipo === "ok" ? { tipo: "ok", vinculos: e.vinculos.filter((v) => v.professor_id !== feito.professor_id) } : e));
      setResultado({ tipo: "info", texto: "Conexão desfeita." });
    } else if (r.erro.tipo === "nao_encontrado") {
      // Já não existia (outro aparelho): mostra a lista de agora.
      setResultado({ tipo: "info", texto: "Esta conexão já não existia. A lista foi atualizada." });
      setTentativa((n) => n + 1);
    } else {
      setResultado({ tipo: "erro", texto: "Não foi possível desfazer. Tente de novo." });
    }
  }, [desfazendo, ocupado, atletaId, opcoes]);

  const vinculos = estado.tipo === "ok" ? estado.vinculos : null;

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
        <Text style={styles.texto}>Quem pode ver os seus treinos.</Text>

        {aviso?.tipo === "conectado" && <Faixa tipo="info" testID="faixa-conectado" texto={`Você está conectado a ${aviso.nome}.`} />}
        {resultado && <Faixa tipo={resultado.tipo} testID="faixa-resultado" texto={resultado.texto} />}

        {estado.tipo === "carregando" && (
          <View>
            <Text accessibilityLiveRegion="polite" style={styles.texto}>
              Carregando...
            </Text>
            <EsqueletoPendentes />
          </View>
        )}

        {estado.tipo === "erro" && (
          <View testID="estado-erro" style={styles.estado}>
            <MaterialIcons name={estado.rede ? "wifi-off" : "error-outline"} size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
            <Text accessibilityRole="alert" style={[styles.texto, { textAlign: "center" }]}>
              {estado.rede ? "Não foi possível falar com o servidor" : "Não foi possível carregar. Tente de novo mais tarde."}
            </Text>
            <Pressable testID="tentar-de-novo" accessibilityRole="button" onPress={tentarDeNovo} style={comFoco([styles.botao, styles.primario, { alignSelf: "stretch" }], styles.foco)}>
              <Text style={styles.primarioTexto}>Tentar de novo</Text>
            </Pressable>
          </View>
        )}

        {vinculos && vinculos.length === 0 && (
          <View testID="estado-vazio" style={styles.estado}>
            <MaterialIcons name="people-outline" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
            <Text accessibilityRole="header" style={styles.estadoTitulo}>
              {TEXTO_VAZIO}
            </Text>
            <Text style={[styles.texto, { textAlign: "center" }]}>{TEXTO_VAZIO_DICA}</Text>
          </View>
        )}

        {vinculos?.map((v) => {
          const ativo = v.estado === "ativo";
          return (
            <View key={v.professor_id} testID={`conexao-${v.professor_id}`} style={styles.cartao}>
              <Text accessibilityRole="header" style={styles.nome}>
                {v.nome}
              </Text>
              <View style={styles.estadoLinha}>
                <MaterialIcons name={ativo ? "check-circle-outline" : "hourglass-empty"} size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
                <Text testID={`estado-${v.professor_id}`} style={styles.texto}>
                  {ativo ? "Conectado" : v.estado === "termo_desatualizado" ? "O termo mudou" : "Aguardando você"}
                </Text>
              </View>
              {ativo && v.conectado_texto ? <Text testID={`desde-${v.professor_id}`} style={styles.texto}>{v.conectado_texto}</Text> : null}
              {!ativo && <Text style={styles.texto}>{DICA_NOVO_CODIGO}</Text>}
              <View style={styles.acoes}>
                {ativo && (
                  <Pressable
                    testID={`ver-${v.professor_id}`}
                    accessibilityRole="button"
                    accessibilityLabel={`O que ${v.nome} vê`}
                    onPress={() => setVendo(v)}
                    style={comFoco([styles.botao, styles.secundario, styles.acao], styles.foco)}
                  >
                    <Text style={styles.secundarioTexto}>O que ele vê</Text>
                  </Pressable>
                )}
                <Pressable
                  testID={`desfazer-${v.professor_id}`}
                  accessibilityRole="button"
                  accessibilityLabel={`Desfazer conexão com ${v.nome}`}
                  onPress={() => setDesfazendo(v)}
                  style={comFoco([styles.botao, styles.secundario, styles.acao], styles.foco)}
                >
                  <Text style={styles.secundarioTexto}>Desfazer</Text>
                </Pressable>
              </View>
            </View>
          );
        })}

        <Pressable testID="tenho-um-codigo" accessibilityRole="button" onPress={aoTerCodigo} style={comFoco([styles.botao, styles.primario], styles.foco)}>
          <Text style={styles.primarioTexto}>Tenho um código</Text>
        </Pressable>
      </View>

      <DialogoConfirmar
        visivel={desfazendo !== null}
        titulo="Desfazer a conexão?"
        texto={
          desfazendo?.estado === "ativo"
            ? `${desfazendo.nome} deixa de ver os seus treinos agora. Para voltar a ver, você precisa de um código novo.`
            : `Para conectar com ${desfazendo?.nome ?? "este professor"} de novo, você vai precisar de um código novo.`
        }
        rotuloManter="Cancelar"
        rotuloConfirmar={ocupado ? "Desfazendo..." : "Desfazer"}
        aoManter={() => !ocupado && setDesfazendo(null)}
        aoConfirmar={desfazer}
      />
      <DialogoTermo
        visivel={vendo !== null}
        nome={vendo?.nome ?? ""}
        estado={termo}
        aoFechar={() => setVendo(null)}
        aoTentar={() => setTentativaTermo((n) => n + 1)}
      />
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
    estadoTitulo: { ...fonte["titulo-secao"], color: cor.texto, textAlign: "center" },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2] },
    nome: { ...fonte["titulo-secao"], color: cor.texto },
    estadoLinha: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    acoes: { flexDirection: "row", gap: espaco[3], marginTop: espaco[2] },
    acao: { flex: 1 },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[3] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto, textAlign: "center" },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
