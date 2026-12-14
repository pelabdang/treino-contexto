import { MaterialIcons } from "@expo/vector-icons";
import { buscarAtividade, type Atividade, type ClimaAtividade, type ErroApi, type FeedbackTreino, type OpcoesCliente, type Resultado } from "@treino/api-client";
import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";
import { CartaoComoFoi, FaixaCheckin } from "./CartaoComoFoi";
import { CartaoCargaForma } from "./CartaoCargaForma";
import { conexaoDesfeitaNoTreino } from "../ficha/api";
import { CartaoCheckinLeitura } from "./CartaoCheckinLeitura";
import { CartaoEsforcos } from "./CartaoEsforcos";
import { CartaoFeedback } from "./CartaoFeedback";
import { CartaoFeedbackAluno } from "./CartaoFeedbackAluno";
import { gerarFeedbackIa, professoresDe, temLeituraNova, type LeituraFeedback } from "../feedbackAluno/api";
import { FeedbackNoTreinoDoAluno } from "./FeedbackNoTreinoDoAluno";
import { CartaoNormal } from "./CartaoNormal";
import { CartaoTransicao } from "./CartaoTransicao";
import { CartoesCheckin } from "./CartoesCheckin";
import { EsqueletoTreino } from "./Esqueleto";
import { MODALIDADES } from "./modalidades";
import { dataCurta } from "./dataCurta";

type Props = {
  apiUrl: string;
  atletaId: number;
  atividadeId: number;
  /** Mostra o botão "Voltar" quando vier. */
  aoVoltar?: () => void;
  /** Abrem a tela de check-in (#299). Sem eles, os cartões "Check-in" e "Carga pela PSE" não aparecem. */
  aoFazerCheckin?: () => void;
  aoEditarCheckin?: () => void;
  /** Muda quando a tela volta ao foco: busca o treino de novo, sem apagar o que já está na tela. */
  atualizar?: number;
  /** Troque nos testes. Padrão: o fetch global. */
  fetchFn?: typeof fetch;
  /** Treino do ALUNO, visto pelo professor (ficha, #708): busca por esta função (rota do professor), só leitura (sem editar check-in nem corrigir transição) e `404` é "Esta conexão foi desfeita.". */
  leitura?: (opcoes: OpcoesCliente) => Promise<Resultado<Atividade>>;
  /** Só com `leitura` (#758): abre a tela de escrever o feedback; `avisoFeedback` é a faixa de quem volta dela. */
  aoEscreverFeedback?: () => void;
  avisoFeedback?: string | null;
};

type Estado = { tipo: "carregando" } | { tipo: "ok"; dados: Atividade } | { tipo: "erro"; erro: ErroApi };

function mensagemErro(erro: ErroApi, leitura = false): string {
  switch (erro.tipo) {
    case "nao_encontrado":
      if (leitura) return conexaoDesfeitaNoTreino(erro) ? "Esta conexão foi desfeita." : "Treino não encontrado";
      return erro.detalhe.detail === "atleta não encontrado" ? "Atleta não encontrado" : "Treino não encontrado";
    case "rede":
      return "Não foi possível falar com o servidor";
    default:
      return "Não foi possível carregar este treino. Tente de novo mais tarde.";
  }
}

export function TelaTreino({ apiUrl, atletaId, atividadeId, aoVoltar, aoFazerCheckin, aoEditarCheckin, atualizar = 0, fetchFn, leitura, aoEscreverFeedback, avisoFeedback }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const [estado, setEstado] = useState<Estado>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);

  const buscar = useCallback((opcoes: OpcoesCliente) => (leitura ? leitura(opcoes) : buscarAtividade(atletaId, atividadeId, opcoes)), [leitura, atletaId, atividadeId]);

  useEffect(() => {
    let ativo = true;
    buscar({ baseUrl: apiUrl, fetch: fetchFn }).then((r) => {
      // Um erro numa atualização em segundo plano não apaga o treino que já está na tela.
      if (ativo) setEstado((atual) => (r.ok ? { tipo: "ok", dados: r.dados } : atual.tipo === "ok" ? atual : { tipo: "erro", erro: r.erro }));
    });
    return () => {
      ativo = false;
    };
  }, [apiUrl, buscar, fetchFn, tentativa, atualizar]);

  const tentarDeNovo = useCallback(() => {
    setEstado({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  }, []);

  // "Atualizar" do cartão Feedback: busca a atividade de novo sem apagar o que está na tela e devolve o feedback novo
  // (`undefined` se a busca falhar). Nada do texto é guardado fora do estado da tela.
  const recarregar = useCallback(async (): Promise<FeedbackTreino | null | undefined> => {
    const r = await buscar({ baseUrl: apiUrl, fetch: fetchFn });
    if (!r.ok) return undefined;
    setEstado({ tipo: "ok", dados: r.dados });
    return r.dados.feedback ?? null;
  }, [apiUrl, buscar, fetchFn]);

  return (
    <ScrollView testID="rolagem-tela" contentContainerStyle={styles.container}>
      {aoVoltar && (
        <Pressable accessibilityRole="button" accessibilityLabel="Voltar" onPress={aoVoltar} style={styles.voltar}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} />
          <Text style={styles.voltarTexto}>Voltar</Text>
        </Pressable>
      )}
      {estado.tipo === "carregando" && (
        <View>
          <Text accessibilityLiveRegion="polite" style={[styles.texto, { marginTop: espaco[2] }]}>
            Carregando o treino...
          </Text>
          <EsqueletoTreino />
        </View>
      )}
      {estado.tipo === "erro" && (
        <View testID="estado-erro" style={styles.estado}>
          <MaterialIcons
            name={estado.erro.tipo === "rede" ? "wifi-off" : "error-outline"}
            size={tamanho.iconeEstado}
            color={tema.cor.erro}
            accessible={false}
          />
          <Text accessibilityRole="alert" style={styles.erro}>
            {mensagemErro(estado.erro, !!leitura)}
          </Text>
          {estado.erro.tipo === "rede" && (
            <Pressable accessibilityRole="button" onPress={tentarDeNovo} style={styles.botao}>
              <Text style={styles.botaoTexto}>Tentar de novo</Text>
            </Pressable>
          )}
          {!!leitura && conexaoDesfeitaNoTreino(estado.erro) && aoVoltar && (
            <Pressable testID="voltar-para-alunos" accessibilityRole="button" onPress={aoVoltar} style={styles.botao}>
              <Text style={styles.botaoTexto}>Voltar para Alunos</Text>
            </Pressable>
          )}
        </View>
      )}
      {estado.tipo === "ok" && (
        <Treino
          atividade={estado.dados}
          styles={styles}
          tema={tema}
          aoAtualizarFeedback={recarregar}
          conexao={{ apiUrl, atletaId, atividadeId, fetchFn }}
          leitura={!!leitura}
          aoEscreverFeedback={aoEscreverFeedback}
          avisoFeedback={avisoFeedback}
          checkin={
            aoFazerCheckin && aoEditarCheckin
              ? {
                  apiUrl,
                  atletaId,
                  fetchFn,
                  aoFazerCheckin,
                  aoEditarCheckin,
                  aoApagado: () => setTentativa((n) => n + 1),
                }
              : undefined
          }
        />
      )}
    </ScrollView>
  );
}

type PropsCheckin = {
  apiUrl: string;
  atletaId: number;
  fetchFn?: typeof fetch;
  aoFazerCheckin: () => void;
  aoEditarCheckin: () => void;
  aoApagado: () => void;
};

type PropsTreino = {
  atividade: Atividade;
  styles: Estilos;
  tema: Tema;
  checkin?: PropsCheckin;
  aoAtualizarFeedback: () => Promise<FeedbackTreino | null | undefined>;
  conexao: { apiUrl: string; atletaId: number; atividadeId: number; fetchFn?: typeof fetch };
  /** Visto pelo professor: sem editar check-in nem corrigir transição. */
  leitura?: boolean;
  aoEscreverFeedback?: () => void;
  avisoFeedback?: string | null;
};

function Treino({ atividade, styles, tema, checkin, aoAtualizarFeedback, conexao, leitura = false, aoEscreverFeedback, avisoFeedback }: PropsTreino) {
  // Ordem do treino v3 (spec inicio-atleta-v3, seção 2): 1 Como foi, 2 Comparado ao seu normal, 3 O que você respondeu, 4 Os tiros,
  // 5 Contexto. Cada bloco é um título para navegar por títulos.
  const fb = atividade.feedback ?? null;
  const convite = !!checkin && fb?.estado === "sem_checkin" && fb.checkin_aberto === true;
  const mod = MODALIDADES[atividade.modalidade];
  // ADR 0019 (#759): só para o atleta e só quando a API já manda os campos novos; senão, o cartão antigo.
  const novo = !leitura && temLeituraNova(atividade) ? (atividade as Atividade & LeituraFeedback) : null;
  return (
    <View>
      <Text accessibilityRole="header" style={styles.titulo}>
        Treino
      </Text>
      <View style={styles.cabecalho}>
        {mod && (
          <View testID="chip-modalidade" style={styles.chip}>
            <MaterialIcons name={mod.icone} size={tamanho.iconePequeno} color={tema.cor[mod.cor]} />
            <Text style={styles.chipTexto}>{mod.nome}</Text>
          </View>
        )}
        <Text style={styles.subtitulo}>
          {dataCurta(atividade.data_local)} às {atividade.hora_local}
        </Text>
      </View>

      <Bloco styles={styles} n={1} titulo="Como foi" />
      <CartaoComoFoi atividade={atividade} />
      {novo ? (
        <CartaoFeedbackAluno
          key={conexao.atividadeId}
          professores={professoresDe(novo.feedback_professor)}
          ia={novo.feedback_ia}
          convite="Peça um feedback da IA sobre este treino."
          gerar={() => gerarFeedbackIa(conexao.atletaId, { escopo: "treino", atividade_id: conexao.atividadeId }, { baseUrl: conexao.apiUrl, fetch: conexao.fetchFn })}
        />
      ) : convite ? (
        <View style={styles.espaco}>
          <FaixaCheckin aoResponder={checkin!.aoFazerCheckin} />
        </View>
      ) : leitura ? (
        <FeedbackNoTreinoDoAluno atividade={atividade} aviso={avisoFeedback} aoEscrever={aoEscreverFeedback} aoAtualizar={aoAtualizarFeedback} />
      ) : (
        <CartaoFeedback feedback={atividade.feedback} aoFazerCheckin={checkin?.aoFazerCheckin} aoAtualizar={aoAtualizarFeedback} />
      )}

      <Bloco styles={styles} n={2} titulo={leitura ? "Comparado ao normal do aluno" : "Comparado ao seu normal"} />
      <CartaoNormal linhaBase={atividade.linha_base} paraProfessor={leitura} />

      {leitura ? (
        <>
          <Bloco styles={styles} n={3} titulo="O que o aluno respondeu" />
          <CartaoCheckinLeitura atividade={atividade} />
        </>
      ) : (
        checkin && (
          <>
            <Bloco styles={styles} n={3} titulo="O que você respondeu" />
            <CartoesCheckin atividade={atividade} {...checkin} />
          </>
        )
      )}

      {(atividade.esforcos?.blocos?.length ?? 0) > 0 && (
        <>
          <Bloco styles={styles} n={4} titulo="Os tiros" />
          <CartaoEsforcos esforcos={atividade.esforcos} />
        </>
      )}

      <Bloco styles={styles} n={5} titulo="Contexto" />
      <View testID="cartao-resumo" style={styles.cartao}>
        <Linha styles={styles} rotulo="Duração" valor={atividade.duracao} />
        {atividade.distancia != null && <Linha styles={styles} rotulo="Distância" valor={atividade.distancia} />}
        {atividade.pace_medio != null && <Linha styles={styles} rotulo="Pace médio" valor={`${atividade.pace_medio} min/km`} />}
        <Linha
          styles={styles}
          rotulo="FC média"
          valor={atividade.fc_media === null ? "sem FC" : `${atividade.fc_media} bpm`}
          suave={atividade.fc_media === null}
        />
      </View>

      <CartaoCargaForma carga={atividade.carga} forma={atividade.forma_do_dia} paraProfessor={leitura} />

      {!leitura && (
      <CartaoTransicao
        transicao={atividade.transicao}
        apiUrl={conexao.apiUrl}
        atletaId={conexao.atletaId}
        atividadeId={conexao.atividadeId}
        fetchFn={conexao.fetchFn}
        aoCorrigido={aoAtualizarFeedback}
      />
      )}

      {atividade.clima && <CartaoClima clima={atividade.clima} styles={styles} tema={tema} />}
    </View>
  );
}

function Bloco({ styles, n, titulo }: { styles: Estilos; n: number; titulo: string }) {
  return (
    <Text accessibilityRole="header" style={styles.bloco}>
      {n} {titulo}
    </Text>
  );
}

function CartaoClima({ clima, styles, tema }: { clima: ClimaAtividade; styles: Estilos; tema: Tema }) {
  const valor = (texto: string | null | undefined) => texto || "sem dado";
  let corpo: ReactNode;
  switch (clima.estado) {
    case "ok":
      corpo = (
        <>
          <Linha styles={styles} rotulo="Temperatura" valor={valor(clima.temperatura_texto)} />
          <Linha styles={styles} rotulo="Sensação térmica" valor={valor(clima.sensacao_texto)} />
          <Linha styles={styles} rotulo="Umidade" valor={valor(clima.umidade_texto)} />
          <Linha styles={styles} rotulo="Vento" valor={valor(clima.vento_texto)} />
          {clima.atribuicao ? <Text style={styles.atribuicao}>{clima.atribuicao}</Text> : null}
        </>
      );
      break;
    case "indoor":
      corpo = <Nota styles={styles} tema={tema} icone="info-outline" texto="Treino em ambiente fechado: não há clima para mostrar." />;
      break;
    case "sem_posicao":
      corpo = <Nota styles={styles} tema={tema} icone="info-outline" texto="O arquivo não tem posição, então não dá para buscar o clima." />;
      break;
    case "pendente":
      corpo = (
        <Nota
          styles={styles}
          tema={tema}
          icone="info-outline"
          texto={
            clima.recente
              ? "O clima deste treino ainda não chegou. Costuma levar até uma semana."
              : "O clima deste treino ainda não foi buscado."
          }
        />
      );
      break;
    case "falha":
      corpo = <Nota styles={styles} tema={tema} icone="warning-amber" alerta texto="Não foi possível obter o clima deste treino." />;
      break;
  }
  return (
    <View testID="cartao-clima" style={styles.cartao}>
      <Text style={styles.cartaoTitulo}>Clima</Text>
      {corpo}
    </View>
  );
}

function Linha({ styles, rotulo, valor, suave }: { styles: Estilos; rotulo: string; valor: string; suave?: boolean }) {
  return (
    <View accessible accessibilityLabel={`${rotulo}, ${valor}`} style={styles.linha}>
      <Text style={styles.rotuloLinha}>{rotulo}</Text>
      <Text style={[styles.valorLinha, suave && styles.valorSuave]}>{valor}</Text>
    </View>
  );
}

function Nota({
  styles,
  tema,
  icone,
  texto,
  alerta,
}: {
  styles: Estilos;
  tema: Tema;
  icone: "info-outline" | "warning-amber";
  texto: string;
  alerta?: boolean;
}) {
  const cor = alerta ? tema.cor.alerta : tema.cor.texto;
  return (
    <View style={[styles.aviso, alerta && { backgroundColor: tema.cor["alerta-suave"] }]}>
      <MaterialIcons name={icone} size={tamanho.iconeMedio} color={cor} />
      <Text style={[styles.avisoTexto, { color: cor }]}>{texto}</Text>
    </View>
  );
}

type Estilos = ReturnType<typeof criarEstilos>;

function criarEstilos({ cor }: Tema, margem: number = espaco[4]) {
  return StyleSheet.create({
    container: {
      padding: margem,
      backgroundColor: cor.fundo,
      flexGrow: 1,
      width: "100%",
      maxWidth: larguraConteudoMax + 2 * margem,
      alignSelf: "center",
    },
    voltar: { flexDirection: "row", alignItems: "center", gap: espaco[2], minHeight: tamanho.alvoMinimo, alignSelf: "flex-start" },
    voltarTexto: { ...fonte.botao, color: cor.link },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    cabecalho: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", columnGap: espaco[3], rowGap: espaco[2], marginTop: espaco[2] },
    chip: {
      flexDirection: "row",
      alignItems: "center",
      gap: espaco[1],
      height: 28,
      paddingHorizontal: espaco[3],
      borderRadius: raio.pilula,
      backgroundColor: cor["superficie-2"],
    },
    chipTexto: { ...fonte.rotulo, color: cor.texto },
    subtitulo: { ...fonte.corpo, color: cor["texto-2"] },
    estado: { alignItems: "center", paddingVertical: espaco[7], gap: espaco[2] },
    erro: { ...fonte.corpo, color: cor.erro, textAlign: "center", marginBottom: espaco[3] },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    botao: {
      alignSelf: "flex-start",
      minHeight: tamanho.botaoAltura,
      justifyContent: "center",
      paddingHorizontal: espaco[4],
      borderRadius: raio.botao,
      backgroundColor: cor.botao,
    },
    botaoTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    cartao: {
      marginTop: espaco[4],
      padding: espaco[4],
      borderRadius: raio.cartao,
      borderWidth: borda.fina,
      borderColor: cor.borda,
      backgroundColor: cor.superficie,
    },
    bloco: { ...fonte["titulo-secao"], color: cor.texto, marginTop: espaco[5], marginBottom: espaco[2] },
    espaco: { marginTop: espaco[3] },
    cartaoTitulo: { ...fonte["titulo-secao"], color: cor.texto, marginBottom: espaco[2] },
    rotulo: { ...fonte.rotulo, color: cor["texto-2"] },
    destaque: { ...fonte["numero-destaque"], color: cor.texto },
    corpo: { ...fonte.corpo, color: cor.texto },
    linha: {
      flexDirection: "row",
      justifyContent: "space-between",
      alignItems: "center",
      minHeight: 44,
      borderBottomWidth: borda.fina,
      borderBottomColor: cor.borda,
    },
    rotuloLinha: { ...fonte.corpo, color: cor["texto-2"] },
    valorLinha: { ...fonte["corpo-forte"], fontVariant: ["tabular-nums"], color: cor.texto },
    valorSuave: { color: cor["texto-2"] },
    atribuicao: { ...fonte.legenda, marginTop: espaco[3], color: cor["texto-2"] },
    aviso: {
      flexDirection: "row",
      alignItems: "flex-start",
      gap: espaco[2],
      padding: espaco[3],
      borderRadius: raio.bloco,
      backgroundColor: cor["superficie-2"],
    },
    avisoTexto: { ...fonte.corpo, flex: 1 },
  });
}
