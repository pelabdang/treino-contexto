// O professor escreve o feedback de uma semana ou de uma quinzena (#773, spec docs/design/telas/feedback-professor.md, Parte 4; onde ela
// diverge da Parte 1, vale a Parte 4; onde diverge da ADR 0019, vale a ADR). Nada sai no nome dele sem o toque em Enviar. O app não calcula
// período, janela nem número: mostra o que a API manda (`periodos[]`, `periodos_enviados[]`, `resumo_periodo`, `limite_caracteres`).
// Privacidade: o texto só vive em memória enquanto a tela está aberta (sem log, endereço, armazenamento nem cache).
import { MaterialIcons } from "@expo/vector-icons";
import { type ComponentRef, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AccessibilityInfo, BackHandler, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, useWindowDimensions, View } from "react-native";

import { contarCaracteres, feedbackDoProfessor, LIMITE_ADR, type FalhaFeedback } from "../feedbackProfessor/api";
import {
  apagarPeriodo,
  buscarTelaPeriodo,
  CODIGOS_422,
  enviarPeriodo,
  milhar,
  pedirRascunhoPeriodo,
  type AlvoPeriodo,
  type DadosTelaPeriodo,
  type EscopoPeriodo,
  type PeriodoItem,
} from "../feedbackProfessor/periodo";
import { primeiroNome } from "../ficha/api";
import { focar } from "../navegacao/foco";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";
import { comFoco } from "../tema/foco";
import { CartaoDaIAPeriodo } from "./CartaoDaIAPeriodo";
import { CartaoResumoPeriodo } from "./CartaoResumoPeriodo";
import { DialogoConfirmar } from "./DialogoConfirmar";
import { EsqueletoPendentes } from "./Esqueleto";
import { Faixa } from "./Faixa";
import { FolhaPeriodo } from "./FolhaPeriodo";

/** Texto exato da ADR 0019 (item 7). A API o manda em `aviso_nomes`; este é a reserva para carregando e erro, quando não há resposta. */
export const AVISO_NOMES_PERIODO = "O seu texto vai à IA como exemplo; evite nomes.";
export const TEXTOS_PERIODO = {
  carregando: "Carregando...",
  erroCarregar: "Não foi possível carregar o período. Tente de novo.",
  semServidor: "Não foi possível falar com o servidor",
  semInternet: "Sem conexão com a internet. Confira o sinal e tente de novo.",
  erroEnviar: "Não foi possível enviar. Tente de novo.",
  erroApagar: "Não foi possível apagar. Tente de novo.",
  textoRecusado: "O texto não foi aceito. Confira o tamanho e tente de novo.",
  textoLongo: "O texto passou do limite. Encurte e tente de novo.",
  textoVazio: "Escreva o texto antes de enviar.",
  periodoInvalido: "Este período não aceita mais texto novo. Escolha outro período.",
  rascunho: "Rascunho da IA: revise antes de enviar.",
  rascunhoRecusado: "Não foi possível gerar o rascunho agora. Escreva o seu texto.",
  rascunhoMuitos: "Muitos rascunhos agora.",
  rascunhoSemTreino: "Este período não tem treinos. Escreva o seu texto.",
  foraDaJanela: "Período com mais de 12 semanas: só é possível editar ou apagar.",
  desfeita: "Esta conexão foi desfeita.",
  apagado: "Feedback apagado.",
};

type Props = {
  apiUrl: string;
  professorId: number | null;
  atletaId: number;
  escopo: EscopoPeriodo;
  /** Nome guardado em memória pela ficha; o da resposta da API vence. */
  nomeConhecido?: string;
  fetchFn?: typeof fetch;
  /** Volta à ficha. */
  aoVoltar: () => void;
  /** Depois de enviar, salvar ou apagar: a frase que a ficha mostra. */
  aoConcluir: (aviso: string) => void;
  /** "Voltar para Alunos" da conexão desfeita. */
  aoIrParaAlunos: () => void;
  /** Avisa a rota que há texto não enviado (para segurar o gesto de voltar). */
  aoMudarPendencia?: (pendente: boolean) => void;
};

type Carga = { tipo: "carregando" } | { tipo: "ok"; dados: DadosTelaPeriodo } | { tipo: "erro"; erro: FalhaFeedback };
type Dialogo = { tipo: "sair" } | { tipo: "apagar" } | { tipo: "substituir"; rascunho: string } | { tipo: "trocar"; periodo: PeriodoItem };
type AvisoFaixa = { tipo: "erro" | "info"; texto: string } | null;
type Nivel = "ok" | "perto" | "excedeu";

const nivelDe = (quantos: number, limite: number): Nivel => (quantos > limite ? "excedeu" : quantos >= limite * 0.9 ? "perto" : "ok");

function anunciar(frase: string) {
  try {
    AccessibilityInfo.announceForAccessibility?.(frase);
  } catch {
    // sem leitor de tela
  }
}

export function TelaFeedbackPeriodo({ apiUrl, professorId, atletaId, escopo, nomeConhecido = "", fetchFn, aoVoltar, aoConcluir, aoIrParaAlunos, aoMudarPendencia }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  // Com fonte grande (a partir de 1,3x) o aviso de nomes preso no alto cobriria o campo ao rolar: ele rola junto com a tela.
  const fonteGrande = useWindowDimensions().fontScale > 1.3;
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);

  const [periodoInicio, setPeriodoInicio] = useState<string | null>(null);
  const [textoPeriodo, setTextoPeriodo] = useState<string | null>(null);
  const [carga, setCarga] = useState<Carga>({ tipo: "carregando" });
  const [listas, setListas] = useState<{ enviados: PeriodoItem[]; recentes: PeriodoItem[] } | null>(null);
  const [tentativa, setTentativa] = useState(0);
  const [texto, setTexto] = useState("");
  const [ocupado, setOcupado] = useState<null | "enviando" | "apagando">(null);
  const [gerando, setGerando] = useState(false);
  const [limitado, setLimitado] = useState(false);
  const [doRascunho, setDoRascunho] = useState(false);
  const [semExemplos, setSemExemplos] = useState<string | null>(null);
  const [faixaRascunho, setFaixaRascunho] = useState<AvisoFaixa>(null);
  const [faixaEnvio, setFaixaEnvio] = useState<string | null>(null);
  const [destacar, setDestacar] = useState(false);
  const [desfeita, setDesfeita] = useState(false);
  const [dialogo, setDialogo] = useState<Dialogo | null>(null);
  const [folha, setFolha] = useState(false);
  const [emFoco, setEmFoco] = useState(false);
  const textoAtual = useRef("");
  const nivelAnterior = useRef<Nivel>("ok");
  const botaoPeriodo = useRef<ComponentRef<typeof Pressable>>(null);
  // Cada troca de período abre uma "geração": o rascunho que chega atrasado não cai em outro período.
  const geracao = useRef(0);
  // Depois de escolher na folha: anuncia "<período> carregada" e devolve o foco ao botão do período.
  const aoTrocar = useRef(false);
  // Recarga silenciosa (o rascunho respondeu `periodo_sem_treino`): o que o professor digitou fica.
  const manterTexto = useRef(false);

  const escrever = useCallback((t: string) => {
    textoAtual.current = t;
    setTexto(t);
  }, []);

  useEffect(() => {
    if (professorId == null) return;
    let vivo = true;
    geracao.current += 1;
    const alvo: AlvoPeriodo = { escopo, periodoInicio };
    buscarTelaPeriodo(professorId, atletaId, alvo, opcoes).then((r) => {
      if (!vivo) return;
      const trocou = aoTrocar.current;
      aoTrocar.current = false;
      if (!r.ok) {
        if (r.erro.tipo === "desfeita") return setDesfeita(true);
        if (trocou) anunciar(TEXTOS_PERIODO.erroCarregar);
        return setCarga({ tipo: "erro", erro: r.erro });
      }
      const dados = r.dados;
      if (manterTexto.current) manterTexto.current = false;
      else {
        const inicial = feedbackDoProfessor(dados.feedback_professor)?.texto ?? "";
        escrever(inicial);
        nivelAnterior.current = nivelDe(contarCaracteres(inicial), dados.limite_caracteres || LIMITE_ADR.periodo);
      }
      setSemExemplos(dados.sem_exemplos_texto ?? null);
      setListas({ enviados: dados.periodos_enviados ?? [], recentes: dados.periodos ?? [] });
      setTextoPeriodo(dados.alvo_texto ?? null);
      setCarga({ tipo: "ok", dados });
      if (trocou) {
        anunciar(`${dados.alvo_texto ?? "Período"} carregada`);
        setTimeout(() => focar(botaoPeriodo.current), 0);
      }
    });
    return () => {
      vivo = false;
    };
  }, [professorId, atletaId, escopo, periodoInicio, opcoes, tentativa, escrever]);

  const dados = carga.tipo === "ok" ? carga.dados : null;
  const nomeCompleto = dados?.aluno_nome || nomeConhecido;
  const nome = nomeCompleto ? primeiroNome(nomeCompleto) : "o aluno";
  const Nome = nomeCompleto ? nome : "O aluno";
  const existente = feedbackDoProfessor(dados?.feedback_professor);
  const original = existente?.texto ?? "";
  const limite = dados?.limite_caracteres || LIMITE_ADR.periodo;
  const quantos = contarCaracteres(texto);
  const excesso = quantos - limite;
  const nivel = nivelDe(quantos, limite);
  const mudou = !!dados && texto !== original && !(original === "" && texto.trim() === "");
  const podeEnviar = !!dados && !ocupado && texto.trim() !== "" && excesso <= 0 && (!existente || texto !== original);
  const chaveAtual = dados?.periodo_inicio ?? periodoInicio;
  const foraDaJanela = !!dados && !!listas && listas.enviados.some((p) => p.periodo_inicio === chaveAtual) && !listas.recentes.some((p) => p.periodo_inicio === chaveAtual);
  const rascunhoDesligado = gerando || limitado || !!ocupado;
  const palavra = escopo === "semana" ? "semana" : "quinzena";

  useEffect(() => {
    aoMudarPendencia?.(mudou);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mudou]);

  // O leitor de tela não lê cada tecla: só ao cruzar 90% e ao passar do limite.
  useEffect(() => {
    if (!dados || nivel === nivelAnterior.current) return;
    nivelAnterior.current = nivel;
    if (nivel === "perto") anunciar(`${milhar(quantos)} de ${milhar(limite)} caracteres`);
    if (nivel === "excedeu") anunciar(`Passou do limite em ${milhar(excesso)} caracteres`);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nivel]);

  const voltarAtras = useCallback(() => {
    if (ocupado) return;
    if (mudou) return setDialogo({ tipo: "sair" });
    aoVoltar();
  }, [ocupado, mudou, aoVoltar]);

  useEffect(() => {
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      voltarAtras();
      return true;
    });
    return () => sub.remove();
  }, [voltarAtras]);

  // Na web, fechar ou recarregar a aba com texto não enviado pede a confirmação do navegador.
  useEffect(() => {
    if (Platform.OS !== "web" || typeof window === "undefined" || !mudou) return;
    const aviso = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", aviso);
    return () => window.removeEventListener("beforeunload", aviso);
  }, [mudou]);

  const trocar = (p: PeriodoItem) => {
    aoTrocar.current = true;
    manterTexto.current = false;
    escrever("");
    nivelAnterior.current = "ok";
    aoMudarPendencia?.(false);
    setDoRascunho(false);
    setFaixaRascunho(null);
    setFaixaEnvio(null);
    setDestacar(false);
    setTextoPeriodo(p.periodo_texto);
    setCarga({ tipo: "carregando" });
    setPeriodoInicio(p.periodo_inicio);
  };

  const escolher = (p: PeriodoItem) => {
    setFolha(false);
    if (p.periodo_inicio === chaveAtual && dados) return setTimeout(() => focar(botaoPeriodo.current), 0);
    if (mudou) return setDialogo({ tipo: "trocar", periodo: p });
    trocar(p);
  };

  const usarRascunho = (rascunho: string) => {
    escrever(rascunho);
    setDoRascunho(true);
    anunciar(TEXTOS_PERIODO.rascunho);
  };

  const alvoAtual = (): AlvoPeriodo => ({ escopo, periodoInicio: dados?.periodo_inicio ?? periodoInicio });

  const gerarRascunho = async () => {
    if (professorId == null || gerando || limitado || ocupado) return;
    const desta = geracao.current;
    setGerando(true);
    setFaixaRascunho(null);
    const r = await pedirRascunhoPeriodo(professorId, atletaId, alvoAtual(), opcoes);
    setGerando(false);
    if (desta !== geracao.current) return;
    if (!r.ok) {
      if (r.erro.tipo === "desfeita") return setDesfeita(true);
      if (r.erro.tipo === "limite_uso") {
        setLimitado(true);
        return setFaixaRascunho({ tipo: "info", texto: [TEXTOS_PERIODO.rascunhoMuitos, r.erro.espere].filter(Boolean).join(" ") });
      }
      if (r.erro.tipo === "validacao" && r.erro.codigo === CODIGOS_422.semTreino) {
        // O período não tem treinos: recarrega (o resumo e o botão mudam) sem tocar no que o professor escreveu.
        manterTexto.current = true;
        setTentativa((n) => n + 1);
        return setFaixaRascunho({ tipo: "info", texto: TEXTOS_PERIODO.rascunhoSemTreino });
      }
      return setFaixaRascunho({ tipo: "info", texto: r.erro.tipo === "rede" ? TEXTOS_PERIODO.semInternet : TEXTOS_PERIODO.rascunhoRecusado });
    }
    setSemExemplos(r.dados.sem_exemplos_texto ?? null);
    const rascunho = r.dados.texto?.trim() ? r.dados.texto : null;
    if (!rascunho) return setFaixaRascunho({ tipo: "info", texto: r.dados.mensagem?.trim() || TEXTOS_PERIODO.rascunhoRecusado });
    // O app nunca apaga texto do professor sem perguntar.
    if (textoAtual.current.trim() !== "") return setDialogo({ tipo: "substituir", rascunho });
    usarRascunho(rascunho);
  };

  const textoDaFalha = (erro: FalhaFeedback, reserva: string): string => {
    if (erro.tipo === "rede") return TEXTOS_PERIODO.semInternet;
    if (erro.tipo !== "validacao") return reserva;
    if (erro.codigo === CODIGOS_422.periodoInvalido) return TEXTOS_PERIODO.periodoInvalido;
    if (erro.codigo === CODIGOS_422.textoLongo) return TEXTOS_PERIODO.textoLongo;
    if (erro.codigo === CODIGOS_422.textoVazio) return TEXTOS_PERIODO.textoVazio;
    return TEXTOS_PERIODO.textoRecusado;
  };

  const concluir = (r: { ok: true } | { ok: false; erro: FalhaFeedback }, aviso: string, reserva: string) => {
    setOcupado(null);
    if (r.ok) {
      anunciar(aviso);
      aoMudarPendencia?.(false);
      return aoConcluir(aviso);
    }
    if (r.erro.tipo === "desfeita") return setDesfeita(true);
    // O texto fica; com `periodo_invalido` a janela andou e o botão do período chama a atenção.
    setDestacar(r.erro.tipo === "validacao" && r.erro.codigo === CODIGOS_422.periodoInvalido);
    setFaixaEnvio(textoDaFalha(r.erro, reserva));
  };

  const enviar = async () => {
    if (professorId == null || !podeEnviar) return;
    setOcupado("enviando");
    setFaixaEnvio(null);
    setDestacar(false);
    const aviso = existente ? `Feedback atualizado para ${nome}.` : `Feedback enviado para ${nome}.`;
    concluir(await enviarPeriodo(professorId, atletaId, alvoAtual(), texto.trim(), opcoes), aviso, TEXTOS_PERIODO.erroEnviar);
  };

  const apagar = async () => {
    if (professorId == null || ocupado) return;
    setDialogo(null);
    setOcupado("apagando");
    setFaixaEnvio(null);
    concluir(await apagarPeriodo(professorId, atletaId, alvoAtual(), opcoes), TEXTOS_PERIODO.apagado, TEXTOS_PERIODO.erroApagar);
  };

  if (desfeita) {
    return (
      <ScrollView testID="tela-feedback-periodo" contentContainerStyle={styles.container}>
        <View testID="conexao-desfeita" style={[styles.coluna, styles.estado]}>
          <MaterialIcons name="info-outline" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
          <Text accessibilityRole="header" style={styles.secao}>
            {TEXTOS_PERIODO.desfeita}
          </Text>
          <Pressable testID="voltar-para-alunos" accessibilityRole="button" onPress={aoIrParaAlunos} style={comFoco([styles.botao, styles.primario, styles.largo], styles.foco)}>
            <Text style={styles.primarioTexto}>Voltar para Alunos</Text>
          </Pressable>
        </View>
      </ScrollView>
    );
  }

  const textoDialogo = {
    sair: { titulo: "Sair sem enviar?", texto: "Seu texto será perdido.", manter: "Continuar escrevendo", confirmar: "Sair" },
    apagar: { titulo: "Apagar este feedback?", texto: `${Nome} deixa de ver o texto.`, manter: "Manter", confirmar: "Apagar" },
    substituir: { titulo: "Substituir o que você escreveu pelo rascunho da IA?", texto: "O texto atual do campo será trocado.", manter: "Manter o meu", confirmar: "Substituir" },
    trocar: { titulo: "Trocar de período sem enviar?", texto: "Seu texto será perdido.", manter: "Continuar escrevendo", confirmar: "Trocar" },
  }[dialogo?.tipo ?? "sair"];
  const rotuloPeriodo = textoPeriodo ?? "Escolher período";

  return (
    <ScrollView testID="tela-feedback-periodo" keyboardShouldPersistTaps="handled" stickyHeaderIndices={fonteGrande ? [] : [1]} contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel={`Voltar: ${nomeCompleto || "aluno"}`} onPress={voltarAtras} style={comFoco(styles.voltar, styles.foco)}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>{nomeCompleto || "Aluno"}</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.titulo}>{`Feedback da ${palavra}`}</Text>
        {/* O período é um título (nível 2) e, ao mesmo tempo, o botão que abre a folha. */}
        <View accessibilityRole="header">
          <Pressable
            ref={botaoPeriodo}
            testID="botao-periodo"
            accessibilityRole="button"
            accessibilityLabel={`${rotuloPeriodo}, trocar período`}
            disabled={!listas}
            accessibilityState={{ disabled: !listas }}
            onPress={() => setFolha(true)}
            style={comFoco([styles.periodo, destacar && styles.periodoDestaque], styles.foco)}
          >
            {/* Sem `numberOfLines`: "Quinzena de 29/12/25 a 11/01/26" pode quebrar em duas linhas com fonte grande. */}
            <Text testID="texto-periodo" style={[styles.periodoTexto, !listas && styles.periodoDesligado]}>
              {rotuloPeriodo}
            </Text>
            {/* Sem a lista de períodos (carregando de primeira ou erro de primeira) o botão está desligado: sem a seta e com a cor de desligado. */}
            {listas ? <MaterialIcons name="expand-more" size={tamanho.iconeGrande} color={tema.cor.link} accessible={false} /> : null}
          </Pressable>
        </View>
        {foraDaJanela ? (
          <Text testID="linha-fora-da-janela" style={styles.legenda}>
            {TEXTOS_PERIODO.foraDaJanela}
          </Text>
        ) : null}
      </View>

      {/* Fica preso no alto ao rolar e é lido antes do resumo. Aparece em todos os estados, também ao trocar de período. */}
      <View style={styles.preso}>
        <View style={styles.colunaSolta}>
          <Faixa tipo="info" testID="aviso-nomes" texto={dados?.aviso_nomes || AVISO_NOMES_PERIODO} />
        </View>
      </View>

      <View style={styles.coluna}>
        {carga.tipo === "carregando" && (
          <View testID="estado-carregando">
            <Text accessibilityLiveRegion="polite" style={styles.texto}>
              {TEXTOS_PERIODO.carregando}
            </Text>
            <EsqueletoPendentes />
          </View>
        )}

        {carga.tipo === "erro" && (
          <View testID="estado-erro" style={styles.estado}>
            <MaterialIcons name={carga.erro.tipo === "rede" ? "wifi-off" : "error-outline"} size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
            <Text accessibilityRole="alert" style={[styles.texto, styles.centro]}>
              {carga.erro.tipo === "rede" ? TEXTOS_PERIODO.semServidor : TEXTOS_PERIODO.erroCarregar}
            </Text>
            <Pressable
              testID="tentar-de-novo"
              accessibilityRole="button"
              onPress={() => {
                setCarga({ tipo: "carregando" });
                setTentativa((n) => n + 1);
              }}
              style={comFoco([styles.botao, styles.primario, styles.largo], styles.foco)}
            >
              <Text style={styles.primarioTexto}>Tentar de novo</Text>
            </Pressable>
          </View>
        )}

        {dados && (
          <>
            <CartaoResumoPeriodo resumo={dados.resumo_periodo} />
            <CartaoDaIAPeriodo feedback={dados.feedback_ia} />

            <View style={styles.grupo}>
              <Text style={styles.rotulo}>{`Seu feedback para ${nome}`}</Text>
              {/* Sem `maxLength`: texto colado nunca é cortado em silêncio (ADR 0019); o excesso aparece e Enviar desliga. */}
              <TextInput
                testID="campo-feedback"
                accessibilityLabel={`Seu feedback para ${nome}`}
                multiline
                value={texto}
                editable={!ocupado}
                onChangeText={(t) => {
                  escrever(t);
                  setDoRascunho(false);
                  setFaixaEnvio(null);
                  setDestacar(false);
                }}
                onFocus={() => setEmFoco(true)}
                onBlur={() => setEmFoco(false)}
                textAlignVertical="top"
                style={[styles.campo, emFoco && styles.campoFoco, !!ocupado && styles.campoDesligado]}
              />
              {/* O contador não é região viva: o leitor de tela só anuncia ao cruzar 90% e ao passar do limite. */}
              <View testID="contador" accessible accessibilityLabel={`${milhar(quantos)} de ${milhar(limite)} caracteres`} style={styles.linha}>
                {nivel !== "ok" && <MaterialIcons name="info-outline" size={tamanho.iconeMedio} color={nivel === "excedeu" ? tema.cor.erro : tema.cor["texto-2"]} accessible={false} />}
                <Text style={[styles.legenda, nivel === "excedeu" && styles.textoErro]}>{`${milhar(quantos)}/${milhar(limite)}`}</Text>
              </View>
              {excesso > 0 && (
                <Text testID="excesso" style={[styles.legenda, styles.textoErro]}>
                  {`Passou do limite em ${milhar(excesso)} caracteres.`}
                </Text>
              )}
              {existente?.enviado_texto ? (
                <Text testID="enviado-em" style={styles.legenda}>
                  {[existente.enviado_texto, existente.editado_texto].filter(Boolean).join(" · ")}
                </Text>
              ) : null}
              {doRascunho && (
                <View testID="linha-rascunho" style={styles.linha}>
                  <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
                  <Text style={[styles.legenda, styles.flexivel]}>{TEXTOS_PERIODO.rascunho}</Text>
                </View>
              )}
              {semExemplos ? (
                <Text testID="sem-exemplos" style={styles.legenda}>
                  {semExemplos}
                </Text>
              ) : null}
            </View>

            {faixaRascunho && <Faixa tipo={faixaRascunho.tipo} testID="faixa-rascunho" texto={faixaRascunho.texto} />}
            {dados.rascunho_disponivel !== false && (
              <Pressable
                testID="usar-rascunho"
                accessibilityRole="button"
                accessibilityState={{ disabled: rascunhoDesligado }}
                disabled={rascunhoDesligado}
                onPress={() => void gerarRascunho()}
                style={comFoco([styles.botao, rascunhoDesligado ? styles.desligado : styles.secundario], styles.foco)}
              >
                <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={rascunhoDesligado ? tema.cor["texto-desligado"] : tema.cor.texto} accessible={false} />
                <Text style={rascunhoDesligado ? styles.desligadoTexto : styles.secundarioTexto}>{gerando ? "Gerando rascunho..." : "Usar rascunho da IA"}</Text>
              </Pressable>
            )}

            {faixaEnvio && <Faixa tipo="erro" testID="faixa-envio" texto={faixaEnvio} />}
            <Pressable
              testID="enviar"
              accessibilityRole="button"
              accessibilityState={{ disabled: !podeEnviar }}
              disabled={!podeEnviar}
              onPress={() => void enviar()}
              style={comFoco([styles.botao, podeEnviar ? styles.primario : styles.desligado], styles.foco)}
            >
              <Text style={podeEnviar ? styles.primarioTexto : styles.desligadoTexto}>
                {ocupado === "enviando" ? "Enviando..." : existente ? "Salvar alterações" : `Enviar para ${nome}`}
              </Text>
            </Pressable>
            {existente && (
              <Pressable
                testID="apagar-feedback"
                accessibilityRole="button"
                accessibilityState={{ disabled: !!ocupado }}
                disabled={!!ocupado}
                onPress={() => setDialogo({ tipo: "apagar" })}
                style={comFoco([styles.botao, styles.apagar], styles.foco)}
              >
                <MaterialIcons name="delete-outline" size={tamanho.iconeMedio} color={tema.cor.erro} accessible={false} />
                <Text style={styles.apagarTexto}>{ocupado === "apagando" ? "Apagando..." : "Apagar feedback"}</Text>
              </Pressable>
            )}
            <Text style={styles.legenda}>{`${Nome} lê este texto no resumo da ${palavra}.`}</Text>
          </>
        )}
      </View>

      {listas && <FolhaPeriodo visivel={folha} enviados={listas.enviados} recentes={listas.recentes} selecionado={chaveAtual} aoEscolher={escolher} aoFechar={() => setFolha(false)} />}

      <DialogoConfirmar
        visivel={!!dialogo}
        titulo={textoDialogo.titulo}
        texto={textoDialogo.texto}
        rotuloManter={textoDialogo.manter}
        rotuloConfirmar={textoDialogo.confirmar}
        focoNoManter={dialogo?.tipo !== "apagar"}
        aoManter={() => setDialogo(null)}
        aoConfirmar={() => {
          if (!dialogo) return;
          if (dialogo.tipo === "apagar") return void apagar();
          setDialogo(null);
          if (dialogo.tipo === "substituir") return usarRascunho(dialogo.rascunho);
          if (dialogo.tipo === "trocar") return trocar(dialogo.periodo);
          aoMudarPendencia?.(false);
          aoVoltar();
        }}
      />
    </ScrollView>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { paddingVertical: margem, gap: espaco[3] },
    coluna: { width: "100%", maxWidth: larguraConteudoMax + 2 * margem, alignSelf: "center", paddingHorizontal: margem, gap: espaco[3] },
    preso: { backgroundColor: cor.fundo, paddingVertical: espaco[1] },
    colunaSolta: { width: "100%", maxWidth: larguraConteudoMax + 2 * margem, alignSelf: "center", paddingHorizontal: margem },
    voltar: { flexDirection: "row", alignItems: "center", alignSelf: "flex-start", gap: espaco[2], minHeight: tamanho.alvoMinimo },
    voltarTexto: { ...fonte.botao, color: cor.link, flexShrink: 1 },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    secao: { ...fonte["titulo-secao"], color: cor.texto },
    periodo: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", alignSelf: "flex-start", gap: espaco[2], paddingHorizontal: espaco[2], borderRadius: raio.botao, borderWidth: 2, borderColor: "transparent" },
    periodoDestaque: { borderColor: cor.erro },
    periodoTexto: { ...fonte["titulo-secao"], color: cor.link, flexShrink: 1 },
    periodoDesligado: { color: cor["texto-desligado"] },
    legenda: { ...fonte.rotulo, color: cor["texto-2"] },
    rotulo: { ...fonte.rotulo, color: cor.texto },
    texto: { ...fonte.corpo, color: cor.texto, flexShrink: 1 },
    textoErro: { color: cor.erro },
    flexivel: { flex: 1 },
    centro: { textAlign: "center" },
    grupo: { gap: espaco[2] },
    linha: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    estado: { alignItems: "center", gap: espaco[3], paddingVertical: espaco[5] },
    campo: { ...fonte.corpo, minHeight: 144, padding: espaco[3], color: cor.texto, backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor["borda-forte"], borderRadius: raio.botao },
    campoFoco: { borderWidth: borda.foco, borderColor: cor.foco },
    campoDesligado: { backgroundColor: cor["superficie-2"] },
    botao: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: espaco[2], borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    largo: { alignSelf: "stretch" },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto },
    desligado: { backgroundColor: cor["superficie-2"] },
    desligadoTexto: { ...fonte.botao, color: cor["texto-desligado"] },
    apagar: { backgroundColor: cor.superficie },
    apagarTexto: { ...fonte.botao, color: cor.erro },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
