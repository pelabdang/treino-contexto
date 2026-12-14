// O professor escreve o feedback de um treino, de uma semana ou de uma quinzena (#758, spec docs/design/telas/feedback-professor.md, Parte 1;
// onde ela diverge da ADR 0019, vale a ADR). Nada sai no nome dele sem o toque em Enviar. O app não calcula período nem resumo: mostra o que a API manda.
// Privacidade: o texto só vive em memória enquanto a tela está aberta (sem log, endereço, armazenamento nem cache).
import { MaterialIcons } from "@expo/vector-icons";
import { type ComponentRef, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AccessibilityInfo, BackHandler, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import {
  apagarFeedback,
  buscarTelaFeedback,
  contarCaracteres,
  enviarFeedback,
  feedbackDoProfessor,
  LIMITE_ADR,
  pedirRascunho,
  type AlvoFeedback,
  type DadosTelaFeedback,
  type EscopoFeedback,
  type FalhaFeedback,
} from "../feedbackProfessor/api";
import { primeiroNome } from "../ficha/api";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";
import { comFoco } from "../tema/foco";
import { BlocoDaIAParaProfessor } from "./BlocoDaIAParaProfessor";
import { DialogoConfirmar } from "./DialogoConfirmar";
import { EsqueletoPendentes } from "./Esqueleto";
import { Faixa } from "./Faixa";

/** Texto exato da ADR 0019 (item 7). A API o manda em `aviso_nomes`; este é a reserva para carregando e erro, quando não há resposta. */
export const AVISO_NOMES = "O seu texto vai à IA como exemplo; evite nomes.";
export const TEXTOS = {
  rascunho: "Rascunho da IA: revise antes de enviar.",
  rascunhoRecusado: "Não foi possível gerar o rascunho agora. Escreva o seu texto.",
  rascunhoMuitos: "Muitos rascunhos agora.",
  erroEnviar: "Não foi possível enviar. Tente de novo.",
  erroApagar: "Não foi possível apagar. Tente de novo.",
  semInternet: "Sem conexão com a internet. Confira o sinal e tente de novo.",
  textoRecusado: "O texto não foi aceito. Confira o tamanho e tente de novo.",
  erroCarregar: "Não foi possível carregar. Tente de novo mais tarde.",
  semServidor: "Não foi possível falar com o servidor",
  desfeita: "Esta conexão foi desfeita.",
  apagado: "Feedback apagado.",
  semTreinosSemana: "Sem treinos nesta semana.",
  semTreinosQuinzena: "Sem treinos nesta quinzena.",
};

const TITULOS: Record<EscopoFeedback, string> = { treino: "Feedback do treino", semana: "Feedback da semana", quinzena: "Feedback da quinzena" };

type Props = {
  apiUrl: string;
  professorId: number | null;
  atletaId: number;
  alvo: AlvoFeedback;
  /** Nome guardado em memória pela ficha; o da resposta da API vence. */
  nomeConhecido?: string;
  fetchFn?: typeof fetch;
  /** Volta à tela de origem (a ficha ou o treino). */
  aoVoltar: () => void;
  /** Depois de enviar, salvar ou apagar: a frase que a tela de origem mostra. */
  aoConcluir: (aviso: string) => void;
  /** "Voltar para Alunos" da conexão desfeita. */
  aoIrParaAlunos: () => void;
  /** Avisa a rota que há texto não enviado (para segurar o gesto de voltar). */
  aoMudarPendencia?: (pendente: boolean) => void;
};

type Carga = { tipo: "carregando" } | { tipo: "ok"; dados: DadosTelaFeedback } | { tipo: "erro"; erro: FalhaFeedback };
type Dialogo = { tipo: "sair" } | { tipo: "apagar" } | { tipo: "substituir"; rascunho: string } | { tipo: "periodo"; periodoInicio: string };
type Falha = { tipo: "erro" | "info"; texto: string } | null;

function anunciar(frase: string) {
  try {
    AccessibilityInfo.announceForAccessibility?.(frase);
  } catch {
    // sem leitor de tela
  }
}

export function TelaEscreverFeedback({ apiUrl, professorId, atletaId, alvo, nomeConhecido = "", fetchFn, aoVoltar, aoConcluir, aoIrParaAlunos, aoMudarPendencia }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);

  const [periodo, setPeriodo] = useState<string | null>(null);
  const escopo = alvo.escopo;
  const atividadeId = alvo.escopo === "treino" ? alvo.atividadeId : 0;
  const alvoDaBusca = useMemo<AlvoFeedback>(
    () => (escopo === "treino" ? { escopo, atividadeId } : { escopo, periodoInicio: periodo }),
    [escopo, atividadeId, periodo],
  );

  const [carga, setCarga] = useState<Carga>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  const [texto, setTexto] = useState("");
  const [ocupado, setOcupado] = useState<null | "enviando" | "apagando">(null);
  const [gerando, setGerando] = useState(false);
  const [limitado, setLimitado] = useState(false);
  const [doRascunho, setDoRascunho] = useState(false);
  const [semExemplos, setSemExemplos] = useState<string | null>(null);
  const [faixaRascunho, setFaixaRascunho] = useState<Falha>(null);
  const [faixaEnvio, setFaixaEnvio] = useState<string | null>(null);
  const [desfeita, setDesfeita] = useState(false);
  const [dialogo, setDialogo] = useState<Dialogo | null>(null);
  const [escolhendo, setEscolhendo] = useState(false);
  const [emFoco, setEmFoco] = useState(false);
  const textoAtual = useRef("");
  const campo = useRef<ComponentRef<typeof TextInput>>(null);
  // Cada troca de alvo abre uma "geração": o rascunho que chega atrasado não cai em outro período.
  const geracao = useRef(0);

  const escrever = useCallback((t: string) => {
    textoAtual.current = t;
    setTexto(t);
  }, []);

  useEffect(() => {
    if (professorId == null) return;
    let vivo = true;
    geracao.current += 1;
    buscarTelaFeedback(professorId, atletaId, alvoDaBusca, opcoes).then((r) => {
      if (!vivo) return;
      if (!r.ok) {
        if (r.erro.tipo === "desfeita") return setDesfeita(true);
        return setCarga({ tipo: "erro", erro: r.erro });
      }
      escrever(feedbackDoProfessor(r.dados.feedback_professor)?.texto ?? "");
      setSemExemplos(r.dados.sem_exemplos_texto ?? null);
      setCarga({ tipo: "ok", dados: r.dados });
    });
    return () => {
      vivo = false;
    };
  }, [professorId, atletaId, alvoDaBusca, opcoes, tentativa, escrever]);

  const dados = carga.tipo === "ok" ? carga.dados : null;
  const nomeCompleto = dados?.aluno_nome || nomeConhecido;
  const nome = nomeCompleto ? primeiroNome(nomeCompleto) : "o aluno";
  const Nome = nomeCompleto ? nome : "O aluno";
  const existente = feedbackDoProfessor(dados?.feedback_professor);
  const original = existente?.texto ?? "";
  const limite = dados?.limite_caracteres || LIMITE_ADR[escopo];
  const quantos = contarCaracteres(texto);
  const excesso = quantos - limite;
  const mudou = !!dados && texto !== original && !(original === "" && texto.trim() === "");
  const podeEnviar = !!dados && !ocupado && texto.trim() !== "" && excesso <= 0 && (!existente || texto !== original);

  useEffect(() => {
    aoMudarPendencia?.(mudou);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mudou]);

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

  const usarRascunho = (rascunho: string) => {
    escrever(rascunho);
    setDoRascunho(true);
    anunciar(TEXTOS.rascunho);
  };

  const gerarRascunho = async () => {
    if (professorId == null || gerando || limitado || ocupado) return;
    const desta = geracao.current;
    setGerando(true);
    setFaixaRascunho(null);
    const r = await pedirRascunho(professorId, atletaId, dados?.periodo_inicio && escopo !== "treino" ? { escopo, periodoInicio: dados.periodo_inicio } : alvoDaBusca, opcoes);
    setGerando(false);
    if (desta !== geracao.current) return;
    if (!r.ok) {
      if (r.erro.tipo === "desfeita") return setDesfeita(true);
      if (r.erro.tipo === "limite_uso") {
        setLimitado(true);
        return setFaixaRascunho({ tipo: "info", texto: [TEXTOS.rascunhoMuitos, r.erro.espere].filter(Boolean).join(" ") });
      }
      return setFaixaRascunho({ tipo: "info", texto: r.erro.tipo === "rede" ? TEXTOS.semInternet : TEXTOS.rascunhoRecusado });
    }
    setSemExemplos(r.dados.sem_exemplos_texto ?? null);
    const rascunho = r.dados.texto?.trim() ? r.dados.texto : null;
    if (!rascunho) return setFaixaRascunho({ tipo: "info", texto: r.dados.mensagem?.trim() || TEXTOS.rascunhoRecusado });
    // O app nunca apaga texto do professor sem perguntar.
    if (textoAtual.current.trim() !== "") return setDialogo({ tipo: "substituir", rascunho });
    usarRascunho(rascunho);
  };

  const alvoDoEnvio = (): AlvoFeedback => (escopo === "treino" ? alvoDaBusca : { escopo, periodoInicio: dados?.periodo_inicio ?? periodo });

  const concluir = (r: { ok: true } | { ok: false; erro: FalhaFeedback }, aviso: string, falhou: string) => {
    setOcupado(null);
    if (r.ok) {
      anunciar(aviso);
      aoMudarPendencia?.(false);
      return aoConcluir(aviso);
    }
    if (r.erro.tipo === "desfeita") return setDesfeita(true);
    setFaixaEnvio(r.erro.tipo === "rede" ? TEXTOS.semInternet : r.erro.tipo === "validacao" ? TEXTOS.textoRecusado : falhou);
  };

  const enviar = async () => {
    if (professorId == null || !podeEnviar) return;
    setOcupado("enviando");
    setFaixaEnvio(null);
    concluir(await enviarFeedback(professorId, atletaId, alvoDoEnvio(), texto.trim(), opcoes), `Feedback enviado para ${nome}.`, TEXTOS.erroEnviar);
  };

  const apagar = async () => {
    if (professorId == null || ocupado) return;
    setDialogo(null);
    setOcupado("apagando");
    setFaixaEnvio(null);
    concluir(await apagarFeedback(professorId, atletaId, alvoDoEnvio(), opcoes), TEXTOS.apagado, TEXTOS.erroApagar);
  };

  const trocarPeriodo = (inicio: string) => {
    setDialogo(null);
    setEscolhendo(false);
    setDoRascunho(false);
    setFaixaRascunho(null);
    setFaixaEnvio(null);
    escrever("");
    setCarga({ tipo: "carregando" });
    setPeriodo(inicio);
  };

  if (desfeita) {
    return (
      <ScrollView testID="tela-escrever-feedback" contentContainerStyle={styles.container}>
        <View testID="conexao-desfeita" style={[styles.coluna, styles.estado]}>
          <MaterialIcons name="info-outline" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
          <Text accessibilityRole="header" style={styles.secao}>
            {TEXTOS.desfeita}
          </Text>
          <Pressable testID="voltar-para-alunos" accessibilityRole="button" onPress={aoIrParaAlunos} style={comFoco([styles.botao, styles.primario, styles.largo], styles.foco)}>
            <Text style={styles.primarioTexto}>Voltar para Alunos</Text>
          </Pressable>
        </View>
      </ScrollView>
    );
  }

  const origem = escopo === "treino" ? (nomeCompleto ? `Treino de ${nomeCompleto}` : "Treino do aluno") : nomeCompleto || "Ficha do aluno";
  const periodos = escopo === "treino" ? [] : (dados?.periodos ?? []);
  const resumo = escopo === "treino" ? null : (dados?.resumo_periodo ?? null);
  const textoDialogo = {
    sair: { titulo: "Sair sem enviar?", texto: "Seu texto será perdido.", manter: "Continuar escrevendo", confirmar: "Sair" },
    periodo: { titulo: "Trocar de período sem enviar?", texto: "Seu texto será perdido.", manter: "Continuar escrevendo", confirmar: "Trocar" },
    apagar: { titulo: "Apagar o feedback?", texto: `${Nome} deixa de ver este texto.`, manter: "Manter", confirmar: "Apagar" },
    substituir: { titulo: "Substituir o que você escreveu pelo rascunho da IA?", texto: "O texto atual do campo será trocado.", manter: "Manter o meu", confirmar: "Substituir" },
  }[dialogo?.tipo ?? "sair"];

  return (
    <ScrollView testID="tela-escrever-feedback" keyboardShouldPersistTaps="handled" stickyHeaderIndices={[1]} contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel={`Voltar: ${origem}`} onPress={voltarAtras} style={comFoco(styles.voltar, styles.foco)}>
          <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
          <Text style={styles.voltarTexto}>{origem}</Text>
        </Pressable>
        <Text accessibilityRole="header" style={styles.titulo}>
          {TITULOS[escopo]}
        </Text>
        {dados?.alvo_texto ? (
          <Text testID="alvo" style={styles.legenda}>
            {dados.alvo_texto}
          </Text>
        ) : null}
      </View>

      {/* Fica preso no alto ao rolar e é lido antes do campo. Aparece em todos os estados. */}
      <View style={styles.preso}>
        <View style={styles.colunaSolta}>
          <Faixa tipo="info" testID="aviso-nomes" texto={dados?.aviso_nomes || AVISO_NOMES} />
        </View>
      </View>

      <View style={styles.coluna}>
        {carga.tipo === "carregando" && (
          <View testID="estado-carregando">
            <Text accessibilityLiveRegion="polite" style={styles.texto}>
              Carregando...
            </Text>
            <EsqueletoPendentes />
          </View>
        )}

        {carga.tipo === "erro" && (
          <View testID="estado-erro" style={styles.estado}>
            <MaterialIcons name={carga.erro.tipo === "rede" ? "wifi-off" : "error-outline"} size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
            <Text accessibilityRole="alert" style={[styles.texto, styles.centro]}>
              {carga.erro.tipo === "rede" ? TEXTOS.semServidor : TEXTOS.erroCarregar}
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
            {periodos.length > 1 && (
              <View style={styles.grupo}>
                <Pressable
                  testID="escolher-periodo"
                  accessibilityRole="button"
                  accessibilityState={{ expanded: escolhendo, disabled: !!ocupado }}
                  disabled={!!ocupado}
                  onPress={() => setEscolhendo((v) => !v)}
                  style={comFoco([styles.botao, styles.secundario], styles.foco)}
                >
                  <MaterialIcons name={escolhendo ? "expand-less" : "expand-more"} size={tamanho.iconeMedio} color={tema.cor.texto} accessible={false} />
                  <Text style={styles.secundarioTexto}>Escolher outro período</Text>
                </Pressable>
                {escolhendo && (
                  <View accessibilityRole="radiogroup" testID="lista-periodos" style={styles.cartao}>
                    {periodos.map((p) => {
                      const marcado = p.periodo_inicio === dados.periodo_inicio;
                      return (
                        <Pressable
                          key={p.periodo_inicio}
                          testID={`periodo-${p.periodo_inicio}`}
                          accessibilityRole="radio"
                          accessibilityState={{ checked: marcado }}
                          onPress={() => {
                            if (marcado) return setEscolhendo(false);
                            if (mudou) return setDialogo({ tipo: "periodo", periodoInicio: p.periodo_inicio });
                            trocarPeriodo(p.periodo_inicio);
                          }}
                          style={comFoco(styles.opcao, styles.foco)}
                        >
                          <MaterialIcons name={marcado ? "radio-button-checked" : "radio-button-unchecked"} size={tamanho.iconeMedio} color={tema.cor.texto} accessible={false} />
                          <Text style={styles.texto}>{p.periodo_texto}</Text>
                        </Pressable>
                      );
                    })}
                  </View>
                )}
              </View>
            )}

            {resumo && (
              <View testID="resumo-periodo" style={styles.cartao}>
                <Text accessibilityRole="header" style={styles.secao}>
                  Resumo do período
                </Text>
                {resumo.frases.length === 0 ? (
                  <Text style={styles.texto}>{resumo.sem_treinos_texto || (escopo === "quinzena" ? TEXTOS.semTreinosQuinzena : TEXTOS.semTreinosSemana)}</Text>
                ) : (
                  resumo.frases.map((f, i) => (
                    <Text key={i} style={styles.texto}>
                      {f}
                    </Text>
                  ))
                )}
              </View>
            )}

            {existente?.enviado_texto ? (
              <View style={styles.grupo}>
                <Text testID="enviado-em" style={styles.legenda}>
                  {existente.enviado_texto}
                </Text>
                {existente.editado_texto ? <Text style={styles.legenda}>{existente.editado_texto}</Text> : null}
              </View>
            ) : null}

            <View style={styles.grupo}>
              <Text style={styles.rotulo}>{`Seu feedback para ${nome}`}</Text>
              {/* Sem `maxLength`: texto colado nunca é cortado em silêncio (ADR 0019); o excesso aparece e Enviar desliga. */}
              <TextInput
                ref={campo}
                testID="campo-feedback"
                accessibilityLabel={`Seu feedback para ${nome}`}
                multiline
                value={texto}
                editable={!ocupado}
                onChangeText={(t) => {
                  escrever(t);
                  setDoRascunho(false);
                  setFaixaEnvio(null);
                }}
                onFocus={() => setEmFoco(true)}
                onBlur={() => setEmFoco(false)}
                textAlignVertical="top"
                style={[styles.campo, emFoco && styles.campoFoco, !!ocupado && styles.campoDesligado]}
              />
              <View testID="contador" style={styles.linha}>
                {quantos >= limite * 0.9 && <MaterialIcons name={excesso > 0 ? "error-outline" : "info-outline"} size={tamanho.iconeMedio} color={excesso > 0 ? tema.cor.erro : tema.cor["texto-2"]} accessible={false} />}
                <Text style={[styles.legenda, excesso > 0 && styles.textoErro]}>{`${quantos}/${limite}`}</Text>
              </View>
              {excesso > 0 && (
                <Text testID="excesso" accessibilityLiveRegion="polite" style={[styles.legenda, styles.textoErro]}>
                  {`Passou do limite em ${excesso}. Encurte o texto para enviar.`}
                </Text>
              )}
              {doRascunho && (
                <View testID="linha-rascunho" style={styles.linha}>
                  <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
                  <Text style={[styles.legenda, styles.flexivel]}>{TEXTOS.rascunho}</Text>
                </View>
              )}
            </View>

            {faixaRascunho && <Faixa tipo={faixaRascunho.tipo} testID="faixa-rascunho" texto={faixaRascunho.texto} />}
            {dados.rascunho_disponivel !== false && (
              <View style={styles.grupo}>
                <Pressable
                  testID="usar-rascunho"
                  accessibilityRole="button"
                  accessibilityState={{ disabled: gerando || limitado || !!ocupado }}
                  disabled={gerando || limitado || !!ocupado}
                  onPress={() => void gerarRascunho()}
                  style={comFoco([styles.botao, styles.secundario], styles.foco)}
                >
                  <MaterialIcons name="auto-awesome" size={tamanho.iconeMedio} color={tema.cor.texto} accessible={false} />
                  <Text style={styles.secundarioTexto}>{gerando ? "Gerando rascunho..." : "Usar rascunho da IA"}</Text>
                </Pressable>
                {semExemplos ? (
                  <Text testID="sem-exemplos" style={styles.legenda}>
                    {semExemplos}
                  </Text>
                ) : null}
              </View>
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
            <Text style={styles.legenda}>{`${Nome} lê este texto ${escopo === "treino" ? "no treino" : "no resumo"}.`}</Text>
            {existente && (
              <Pressable
                testID="apagar-feedback"
                accessibilityRole="button"
                accessibilityState={{ disabled: !!ocupado }}
                disabled={!!ocupado}
                onPress={() => setDialogo({ tipo: "apagar" })}
                style={comFoco(styles.botao, styles.foco)}
              >
                <Text style={styles.apagarTexto}>{ocupado === "apagando" ? "Apagando..." : "Apagar feedback"}</Text>
              </Pressable>
            )}

            <BlocoDaIAParaProfessor feedback={dados.feedback_ia} />
          </>
        )}
      </View>

      <DialogoConfirmar
        visivel={!!dialogo}
        titulo={textoDialogo.titulo}
        texto={textoDialogo.texto}
        rotuloManter={textoDialogo.manter}
        rotuloConfirmar={textoDialogo.confirmar}
        focoNoManter={dialogo?.tipo === "substituir" || dialogo?.tipo === "sair"}
        aoManter={() => setDialogo(null)}
        aoConfirmar={() => {
          if (!dialogo) return;
          if (dialogo.tipo === "apagar") return void apagar();
          if (dialogo.tipo === "periodo") return trocarPeriodo(dialogo.periodoInicio);
          setDialogo(null);
          if (dialogo.tipo === "substituir") return usarRascunho(dialogo.rascunho);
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
    legenda: { ...fonte.rotulo, color: cor["texto-2"] },
    rotulo: { ...fonte.rotulo, color: cor.texto },
    texto: { ...fonte.corpo, color: cor.texto, flexShrink: 1 },
    textoErro: { color: cor.erro },
    flexivel: { flex: 1 },
    centro: { textAlign: "center" },
    grupo: { gap: espaco[2] },
    linha: { flexDirection: "row", alignItems: "center", gap: espaco[2] },
    estado: { alignItems: "center", gap: espaco[3], paddingVertical: espaco[5] },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2] },
    opcao: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", gap: espaco[2] },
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
    apagarTexto: { ...fonte.botao, color: cor.erro },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
