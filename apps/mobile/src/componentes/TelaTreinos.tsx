// Aba "Treinos": todos os treinos, mais recente primeiro, rolagem infinita pelo cursor `proximo`. Filtros: modalidade e "Sem check-in".
// Cartão de atividade no formato proposto pela Lia (identidade v2): ícone e nome da modalidade, data e hora, fileira de números e selos de
// estado em ícone e palavra. Tokens atuais (a identidade v2 chega depois, com cantos mais discretos). Nada de saúde vai para log.
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ActivityIndicator, FlatList, Pressable, StyleSheet, Text, View } from "react-native";

import { BotaoEnviarFit } from "./BotaoEnviarFit";
import { buscarTreinos, type ItemTreino, type ModalidadeFiltro } from "../treinos/api";
import { comFoco } from "../tema/foco";
import { EsqueletoPendentes } from "./Esqueleto";
import { CartaoTreino } from "./CartaoTreino";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  apiUrl: string;
  atletaId: number;
  aoAbrirTreino: (atividadeId: number) => void;
  /** Abre já filtrada pelos treinos sem check-in (link "Check-ins pendentes" do Início). */
  semCheckinInicial?: boolean;
  /** Muda quando a aba volta ao foco: busca a primeira página de novo. */
  atualizar?: number;
  /** Abre a lista "Sem check-in" (#727). Sem ele, a linha "N treinos sem check-in ›" não aparece. */
  aoAbrirSemCheckin?: () => void;
  fetchFn?: typeof fetch;
  limite?: number;
  /** Depois de enviar um FIT com sucesso a lista é buscada de novo; esta função avisa o resto do app (selo da aba). */
  aoEnviar?: () => void;
};

type Estado = { tipo: "carregando" } | { tipo: "erro"; rede: boolean } | { tipo: "ok" };

export const TEXTO_TODAS = "Todas as modalidades";
const CHIPS: { valor: ModalidadeFiltro | null; texto: string }[] = [
  { valor: null, texto: TEXTO_TODAS },
  { valor: "corrida", texto: "Corrida" },
  { valor: "natacao", texto: "Natação" },
  { valor: "ciclismo", texto: "Ciclismo" },
];

export const TEXTO_VAZIO = "Nenhum treino ainda. Envie o arquivo do seu relógio e a análise aparece aqui.";
export const TEXTO_VAZIO_FILTRO = "Nenhum treino com esses filtros.";
export const TEXTO_FIM = "Esses são todos os seus treinos.";

export function TelaTreinos({ apiUrl, atletaId, aoAbrirTreino, semCheckinInicial = false, atualizar = 0, aoAbrirSemCheckin, fetchFn, limite = 20, aoEnviar }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [modalidade, setModalidade] = useState<ModalidadeFiltro | null>(null);
  const [semCheckin, setSemCheckin] = useState(semCheckinInicial);
  const [itens, setItens] = useState<ItemTreino[]>([]);
  const [proximo, setProximo] = useState<string | null>(null);
  const [estado, setEstado] = useState<Estado>({ tipo: "carregando" });
  const [maisCarregando, setMaisCarregando] = useState(false);
  const [maisErro, setMaisErro] = useState(false);
  const [tentativa, setTentativa] = useState(0);
  // "3 treinos sem check-in": o texto pronto da API (`sem_checkin_texto`, o mesmo em toda página; nulo com zero). O app não conta.
  const [semCheckinTexto, setSemCheckinTexto] = useState<string | null>(null);
  const [recarregar, setRecarregar] = useState(0);
  // Cada busca de primeira página invalida as respostas atrasadas das anteriores (troca de filtro).
  const geracao = useRef(0);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);

  // `semCheckinInicial` muda quando o link do Início leva à aba já filtrada.
  const [semCheckinDe, setSemCheckinDe] = useState(semCheckinInicial);
  if (semCheckinDe !== semCheckinInicial) {
    setSemCheckinDe(semCheckinInicial);
    setSemCheckin(semCheckinInicial);
  }

  useEffect(() => {
    const minha = ++geracao.current;
    buscarTreinos(atletaId, { limite, modalidade, checkinPendente: semCheckin }, opcoes).then((r) => {
      if (minha !== geracao.current) return;
      // Uma busca nova invalida a página seguinte em andamento: sem isto, `maisCarregando` ficava preso em true
      // (a resposta atrasada é descartada e nunca o desligava) e a rolagem infinita parava.
      setMaisCarregando(false);
      if (r.ok) {
        setItens(r.dados.itens);
        setSemCheckinTexto((r.dados as { sem_checkin_texto?: string | null }).sem_checkin_texto ?? null);
        setProximo(r.dados.proximo ?? null);
        setMaisErro(false);
        setEstado({ tipo: "ok" });
      } else {
        // Um erro ao atualizar em segundo plano não apaga a lista que já está na tela.
        setEstado((atual) => (atual.tipo === "ok" ? atual : { tipo: "erro", rede: r.erro.tipo === "rede" }));
      }
    });
  }, [atletaId, limite, modalidade, semCheckin, opcoes, tentativa, atualizar, recarregar]);

  const escolher = useCallback((m: ModalidadeFiltro | null) => {
    setModalidade(m);
    setItens([]);
    setProximo(null);
    setEstado({ tipo: "carregando" });
  }, []);
  const alternarSemCheckin = useCallback(() => {
    setSemCheckin((v) => !v);
    setItens([]);
    setProximo(null);
    setEstado({ tipo: "carregando" });
  }, []);
  const tentarDeNovo = useCallback(() => {
    setEstado({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  }, []);

  const enviado = useCallback(() => {
    setRecarregar((n) => n + 1);
    aoEnviar?.();
  }, [aoEnviar]);

  const carregarMais = useCallback(async () => {
    if (!proximo || maisCarregando || estado.tipo !== "ok") return;
    const minha = geracao.current;
    setMaisCarregando(true);
    setMaisErro(false);
    const r = await buscarTreinos(atletaId, { limite, modalidade, checkinPendente: semCheckin, antesDe: proximo }, opcoes);
    if (minha !== geracao.current) return;
    setMaisCarregando(false);
    if (r.ok) {
      setItens((atual) => [...atual, ...r.dados.itens.filter((n) => !atual.some((a) => a.atividade_id === n.atividade_id))]);
      setProximo(r.dados.proximo ?? null);
    } else {
      setMaisErro(true);
    }
  }, [proximo, maisCarregando, estado.tipo, atletaId, limite, modalidade, semCheckin, opcoes]);

  const filtrado = modalidade !== null || semCheckin;

  const cabecalho = (
    <View style={styles.cabecalho}>
      <View style={styles.titulos}>
        <Text accessibilityRole="header" style={styles.titulo}>
          Treinos
        </Text>
        <BotaoEnviarFit apiUrl={apiUrl} atletaId={atletaId} fetchFn={fetchFn} aoEnviar={enviado} rotulo="Enviar FIT" />
      </View>
      {aoAbrirSemCheckin && semCheckinTexto && (
        <Pressable testID="linha-sem-checkin" accessibilityRole="button" accessibilityLabel={`${semCheckinTexto}. Abre a lista.`} onPress={aoAbrirSemCheckin} style={comFoco(styles.linhaSemCheckin, styles.foco)}>
          <MaterialIcons name="assignment" size={tamanho.iconeMedio} color={tema.cor.alerta} accessible={false} />
          <Text style={styles.linhaSemCheckinTexto}>{semCheckinTexto}</Text>
          <MaterialIcons name="chevron-right" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
        </Pressable>
      )}
      <View accessibilityRole="radiogroup" style={styles.chips}>
        {CHIPS.map((c) => {
          const marcado = modalidade === c.valor;
          return (
            <Pressable
              key={c.texto}
              testID={`chip-${c.valor ?? "todos"}`}
              accessibilityRole="radio"
              accessibilityState={{ checked: marcado, selected: marcado }}
              onPress={() => escolher(c.valor)}
              style={comFoco([styles.chip, marcado && styles.chipMarcado], styles.foco)}
            >
              {marcado && <MaterialIcons name="check" size={tamanho.iconePequeno} color={tema.cor.link} accessible={false} />}
              <Text style={[styles.chipTexto, marcado && styles.chipTextoMarcado]}>{c.texto}</Text>
            </Pressable>
          );
        })}
        <Pressable
          testID="chip-sem-checkin"
          accessibilityRole="checkbox"
          accessibilityState={{ checked: semCheckin }}
          onPress={alternarSemCheckin}
          style={comFoco([styles.chip, semCheckin && styles.chipMarcado], styles.foco)}
        >
          <MaterialIcons name={semCheckin ? "check" : "assignment"} size={tamanho.iconePequeno} color={semCheckin ? tema.cor.link : tema.cor["texto-2"]} accessible={false} />
          <Text style={[styles.chipTexto, semCheckin && styles.chipTextoMarcado]}>Sem check-in</Text>
        </Pressable>
      </View>
    </View>
  );

  const rodape = (
    <View style={styles.rodape}>
      {estado.tipo === "ok" && maisCarregando && <ActivityIndicator testID="carregando-mais" color={tema.cor.link} />}
      {estado.tipo === "ok" && maisErro && (
        <View style={styles.maisErro}>
          <Text accessibilityRole="alert" style={styles.erro}>
            Não foi possível carregar mais treinos.
          </Text>
          <Pressable testID="tentar-mais" accessibilityRole="button" onPress={carregarMais} style={comFoco([styles.botao], styles.foco)}>
            <Text style={styles.botaoTexto}>Tentar de novo</Text>
          </Pressable>
        </View>
      )}
      {estado.tipo === "ok" && !proximo && itens.length > 0 && (
        <Text testID="fim-da-lista" style={styles.legenda}>
          {TEXTO_FIM}
        </Text>
      )}
    </View>
  );

  return (
    <FlatList
      testID="tela-treinos"
      data={estado.tipo === "ok" ? itens : []}
      keyExtractor={(i) => String(i.atividade_id)}
      renderItem={({ item }) => <CartaoTreino item={item} aoAbrir={() => aoAbrirTreino(item.atividade_id)} />}
      onEndReached={carregarMais}
      onEndReachedThreshold={0.5}
      contentContainerStyle={styles.container}
      ListHeaderComponent={cabecalho}
      ListEmptyComponent={
        <View>
          {estado.tipo === "carregando" && (
            <View>
              <Text accessibilityLiveRegion="polite" style={styles.texto}>
                Carregando seus treinos...
              </Text>
              <EsqueletoPendentes />
            </View>
          )}
          {estado.tipo === "erro" && (
            <View testID="estado-erro" style={styles.estado}>
              <MaterialIcons name={estado.rede ? "wifi-off" : "error-outline"} size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
              <Text accessibilityRole="alert" style={styles.erro}>
                {estado.rede ? "Não foi possível falar com o servidor" : "Não foi possível carregar os treinos. Tente de novo mais tarde."}
              </Text>
              <Pressable testID="tentar-de-novo" accessibilityRole="button" onPress={tentarDeNovo} style={comFoco([styles.botao], styles.foco)}>
                <Text style={styles.botaoTexto}>Tentar de novo</Text>
              </Pressable>
            </View>
          )}
          {estado.tipo === "ok" && (
            <View testID="estado-vazio" style={styles.estado}>
              <MaterialIcons name="fitness-center" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
              <Text accessibilityRole="header" style={styles.estadoTitulo}>
                {filtrado ? TEXTO_VAZIO_FILTRO : TEXTO_VAZIO}
              </Text>
              {!filtrado && <BotaoEnviarFit apiUrl={apiUrl} atletaId={atletaId} fetchFn={fetchFn} aoEnviar={enviado} variante="primario" rotulo="Enviar FIT" />}
            </View>
          )}
        </View>
      }
      ListFooterComponent={rodape}
    />
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignSelf: "center", width: "100%", maxWidth: larguraConteudoMax + 2 * margem, flexGrow: 1 },
    titulos: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: espaco[3], flexWrap: "wrap" },
    linhaSemCheckin: { minHeight: tamanho.alvoMinimo, flexDirection: "row", alignItems: "center", gap: espaco[2] },
    linhaSemCheckinTexto: { ...fonte["corpo-forte"], color: cor.texto, flex: 1 },
    cabecalho: { gap: espaco[3], marginBottom: espaco[3] },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    chips: { flexDirection: "row", flexWrap: "wrap", gap: espaco[2] },
    chip: { minHeight: tamanho.alvoMinimo, flexDirection: "row", alignItems: "center", gap: espaco[1], paddingHorizontal: espaco[3], borderRadius: raio.pilula, borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    chipMarcado: { backgroundColor: cor["marca-suave"], borderColor: cor.link },
    chipTexto: { ...fonte.rotulo, color: cor.texto },
    chipTextoMarcado: { color: cor.link },
    estado: { alignItems: "center", paddingVertical: espaco[7], gap: espaco[2] },
    estadoTitulo: { ...fonte["titulo-secao"], color: cor.texto, textAlign: "center" },
    erro: { ...fonte.corpo, color: cor.erro, textAlign: "center" },
    botao: { minHeight: tamanho.botaoAltura, justifyContent: "center", paddingHorizontal: espaco[4], borderRadius: raio.botao, backgroundColor: cor.botao },
    botaoTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    rodape: { paddingVertical: espaco[4], alignItems: "center" },
    maisErro: { alignItems: "center", gap: espaco[2] },
    legenda: { ...fonte.legenda, color: cor["texto-2"] },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
