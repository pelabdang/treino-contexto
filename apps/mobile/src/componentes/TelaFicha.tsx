// Ficha do aluno, para o professor (#708, spec docs/design/telas/professor-e-conexoes.md, "Ficha do aluno"): cabeçalho, seletor Resumo, Treinos e Semana.
// SOMENTE LEITURA: nada de criar, mover ou comentar treino; sem Evolução e sem as conversas do atleta com o chat (decisão 7 do Angelo). O app não calcula:
// as frases de dado (análise da quinzena, recuperação, "Último treino", "Conectada desde") vêm prontas da API. `404` é sempre "Esta conexão foi desfeita."
import { MaterialIcons } from "@expo/vector-icons";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { desfazerConexao } from "../alunos/api";
import { buscarResumo, buscarSemanaDoAluno, buscarTreinosDoAluno, conexaoDesfeita, primeiroNome, type ResumoAluno, type SemanaDoAluno } from "../ficha/api";
import { comFoco } from "../tema/foco";
import type { ItemTreino, ModalidadeFiltro } from "../treinos/api";
import { CartaoQuinzena } from "./CartaoQuinzena";
import { CartaoTreino, TIPOS } from "./CartaoTreino";
import { DialogoConfirmar } from "./DialogoConfirmar";
import { EsqueletoPendentes } from "./Esqueleto";
import { Faixa } from "./Faixa";
import { MODALIDADES } from "./modalidades";
import { borda, espaco, fonte, larguraConteudoMax, raio, tamanho, useMargemTela, useTema, type Tema } from "../tema";

type Props = {
  apiUrl: string;
  professorId: number | null;
  atletaId: number;
  fetchFn?: typeof fetch;
  /** Muda quando a tela volta ao foco: busca de novo (sem apagar o que já está na tela). */
  atualizar?: unknown;
  aoVoltar: () => void;
  aoAbrirTreino: (atividadeId: number) => void;
  /** Depois de desfazer: a rota leva à lista de Alunos com o aviso. */
  aoDesfeita: (nome: string) => void;
  /** Chat do professor sobre o aluno (Meta 16, outra issue). Sem ele o botão não aparece. */
  aoPerguntar?: () => void;
  /** Avisa o nome do aluno quando a ficha carrega (a rota o guarda em memória para o chat do professor). */
  aoConhecerNome?: (nome: string) => void;
  /** Feedback da semana ou da quinzena (#773). Sem ele o cartão "Feedback para o período" não aparece. */
  aoEscreverFeedback?: (periodo: "semana" | "quinzena") => void;
  /** "Feedback enviado para Ana." de quem volta da tela de escrever (anunciada). */
  aviso?: string | null;
};

type Secao = "resumo" | "treinos" | "semana";
const SECOES: { id: Secao; texto: string }[] = [
  { id: "resumo", texto: "Resumo" },
  { id: "treinos", texto: "Treinos" },
  { id: "semana", texto: "Semana" },
];
const CHIPS: { valor: ModalidadeFiltro | null; texto: string }[] = [
  { valor: null, texto: "Todos" },
  { valor: "corrida", texto: "Corrida" },
  { valor: "natacao", texto: "Natação" },
  { valor: "ciclismo", texto: "Ciclismo" },
];
const LIMITE = 10;

type Carga<T> = { tipo: "carregando" } | { tipo: "ok"; dados: T } | { tipo: "erro"; rede: boolean };

export const TEXTO_DESFEITA = "Esta conexão foi desfeita.";

export function TelaFicha({ apiUrl, professorId, atletaId, fetchFn, atualizar = 0, aoVoltar, aoAbrirTreino, aoDesfeita, aoPerguntar, aoConhecerNome, aoEscreverFeedback, aviso }: Props) {
  const tema = useTema();
  const margem = useMargemTela();
  const styles = useMemo(() => criarEstilos(tema, margem), [tema, margem]);
  const opcoes = useMemo(() => ({ baseUrl: apiUrl, fetch: fetchFn }), [apiUrl, fetchFn]);
  const [secao, setSecao] = useState<Secao>("resumo");
  const [desfeita, setDesfeita] = useState(false);
  const [resumo, setResumo] = useState<Carga<ResumoAluno>>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  const [menu, setMenu] = useState(false);
  const [confirmando, setConfirmando] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const [falhaDesfazer, setFalhaDesfazer] = useState(false);

  useEffect(() => {
    if (professorId == null) return;
    let vivo = true;
    buscarResumo(professorId, atletaId, opcoes).then((r) => {
      if (!vivo) return;
      if (r.ok) return setResumo({ tipo: "ok", dados: r.dados });
      if (conexaoDesfeita(r.erro)) return setDesfeita(true);
      // Em uma atualização, a ficha de antes fica: só o carregamento inicial vira tela de erro.
      setResumo((e) => (e.tipo === "ok" ? e : { tipo: "erro", rede: r.erro.tipo === "rede" }));
    });
    return () => {
      vivo = false;
    };
  }, [professorId, atletaId, opcoes, tentativa, atualizar]);

  const tentarDeNovo = useCallback(() => {
    setResumo({ tipo: "carregando" });
    setTentativa((n) => n + 1);
  }, []);

  const nome = resumo.tipo === "ok" ? resumo.dados.nome : "";
  useEffect(() => {
    if (nome) aoConhecerNome?.(nome);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nome]);

  const desfazer = useCallback(async () => {
    if (professorId == null || ocupado) return;
    setOcupado(true);
    setFalhaDesfazer(false);
    const r = await desfazerConexao(professorId, atletaId, opcoes);
    setOcupado(false);
    setConfirmando(false);
    if (r.ok || conexaoDesfeita(r.erro)) return aoDesfeita(nome);
    setFalhaDesfazer(true);
  }, [professorId, ocupado, atletaId, opcoes, aoDesfeita, nome]);

  if (desfeita) {
    return (
      <ScrollView testID="tela-ficha" contentContainerStyle={styles.container}>
        <View testID="conexao-desfeita" style={[styles.coluna, styles.estado]}>
          <MaterialIcons name="info-outline" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
          <Text accessibilityRole="header" style={styles.estadoTitulo}>
            {TEXTO_DESFEITA}
          </Text>
          <Pressable testID="voltar-para-alunos" accessibilityRole="button" onPress={aoVoltar} style={comFoco([styles.botao, styles.primario, { alignSelf: "stretch" }], styles.foco)}>
            <Text style={styles.primarioTexto}>Voltar para Alunos</Text>
          </Pressable>
        </View>
      </ScrollView>
    );
  }

  return (
    <ScrollView testID="tela-ficha" contentContainerStyle={styles.container}>
      <View style={styles.coluna}>
        <View style={styles.barra}>
          <Pressable testID="voltar" accessibilityRole="button" accessibilityLabel="Voltar para Alunos" onPress={aoVoltar} style={comFoco(styles.voltar, styles.foco)}>
            <MaterialIcons name="arrow-back" size={tamanho.iconeMedio} color={tema.cor.link} accessible={false} />
            <Text style={styles.voltarTexto}>Alunos</Text>
          </Pressable>
          {resumo.tipo === "ok" && (
            <Pressable testID="mais" accessibilityRole="button" accessibilityLabel="Mais ações" accessibilityState={{ expanded: menu }} onPress={() => setMenu((m) => !m)} style={comFoco(styles.mais, styles.foco)}>
              <MaterialIcons name="more-horiz" size={tamanho.iconeGrande} color={tema.cor.texto} accessible={false} />
            </Pressable>
          )}
        </View>
        {menu && resumo.tipo === "ok" && (
          <View testID="menu-mais" style={styles.menu}>
            <Pressable
              testID="desfazer-conexao"
              accessibilityRole="button"
              onPress={() => {
                setMenu(false);
                setConfirmando(true);
              }}
              style={comFoco(styles.menuItem, styles.foco)}
            >
              <Text style={styles.menuTexto}>Desfazer conexão</Text>
            </Pressable>
          </View>
        )}

        {resumo.tipo === "carregando" && (
          <View>
            <Text accessibilityLiveRegion="polite" style={styles.texto}>
              Carregando a ficha...
            </Text>
            <EsqueletoPendentes />
          </View>
        )}

        {resumo.tipo === "erro" && (
          <View testID="estado-erro" style={styles.estado}>
            <MaterialIcons name={resumo.rede ? "wifi-off" : "error-outline"} size={tamanho.iconeEstado} color={tema.cor.erro} accessible={false} />
            <Text accessibilityRole="alert" style={[styles.texto, { textAlign: "center" }]}>
              {resumo.rede ? "Não foi possível falar com o servidor" : "Não foi possível carregar. Tente de novo mais tarde."}
            </Text>
            <Pressable testID="tentar-de-novo" accessibilityRole="button" onPress={tentarDeNovo} style={comFoco([styles.botao, styles.primario, { alignSelf: "stretch" }], styles.foco)}>
              <Text style={styles.primarioTexto}>Tentar de novo</Text>
            </Pressable>
          </View>
        )}

        {resumo.tipo === "ok" && (
          <>
            <View>
              <Text accessibilityRole="header" style={styles.titulo}>
                {resumo.dados.nome}
              </Text>
              <Text testID="conectado" style={styles.legenda}>
                {resumo.dados.conectado_texto}
              </Text>
            </View>
            {aoPerguntar && (
              <Pressable testID="perguntar" accessibilityRole="button" onPress={aoPerguntar} style={comFoco([styles.botao, styles.primario], styles.foco)}>
                <Text style={styles.primarioTexto}>{`Perguntar sobre ${primeiroNome(resumo.dados.nome)}`}</Text>
              </Pressable>
            )}
            {aviso ? <Faixa tipo="info" testID="faixa-feedback-enviado" texto={aviso} /> : null}
            {falhaDesfazer && <Faixa tipo="erro" testID="faixa-desfazer" texto="Não foi possível desfazer. Tente de novo." />}

            <View accessibilityRole="tablist" style={styles.segmentado}>
              {SECOES.map((s) => {
                const ativa = s.id === secao;
                return (
                  <Pressable
                    key={s.id}
                    testID={`secao-${s.id}`}
                    accessibilityRole="tab"
                    accessibilityState={{ selected: ativa }}
                    onPress={() => setSecao(s.id)}
                    style={comFoco([styles.aba, ativa && styles.abaAtiva], styles.foco)}
                  >
                    <Text style={[styles.abaTexto, ativa && styles.abaTextoAtiva]}>{s.texto}</Text>
                  </Pressable>
                );
              })}
            </View>

            {secao === "resumo" && <SecaoResumo dados={resumo.dados} aoAbrirTreino={aoAbrirTreino} aoEscreverFeedback={aoEscreverFeedback} styles={styles} tema={tema} />}
            {secao === "treinos" && <SecaoTreinos professorId={professorId} atletaId={atletaId} opcoes={opcoes} atualizar={atualizar} aoAbrirTreino={aoAbrirTreino} aoDesfeita={() => setDesfeita(true)} styles={styles} />}
            {secao === "semana" && <SecaoSemana professorId={professorId} atletaId={atletaId} nome={resumo.dados.nome} opcoes={opcoes} aoDesfeita={() => setDesfeita(true)} styles={styles} />}
          </>
        )}
      </View>

      <DialogoConfirmar
        visivel={confirmando}
        titulo="Desfazer a conexão?"
        texto={`Você deixa de ver os treinos de ${nome}. Para voltar a ver, a pessoa precisa aceitar um código novo.`}
        rotuloManter="Cancelar"
        rotuloConfirmar={ocupado ? "Desfazendo..." : "Desfazer"}
        aoManter={() => !ocupado && setConfirmando(false)}
        aoConfirmar={desfazer}
      />
    </ScrollView>
  );
}

type Estilos = ReturnType<typeof criarEstilos>;

function SecaoResumo({ dados, aoAbrirTreino, aoEscreverFeedback, styles, tema }: { dados: ResumoAluno; aoAbrirTreino: (id: number) => void; aoEscreverFeedback?: (periodo: "semana" | "quinzena") => void; styles: Estilos; tema: Tema }) {
  // Escrever é a ação seguinte à leitura: o cartão fica no fim do Resumo, também sem treinos (o professor pode escrever à mão).
  const feedback = aoEscreverFeedback ? <CartaoFeedbackPeriodo aoEscrever={aoEscreverFeedback} styles={styles} /> : null;
  if (dados.sem_treinos) {
    return (
      <View style={{ gap: espaco[3] }}>
        <View testID="resumo-sem-treinos" style={styles.estado}>
          <MaterialIcons name="show-chart" size={tamanho.iconeEstado} color={tema.cor["texto-2"]} accessible={false} />
          <Text style={[styles.texto, { textAlign: "center" }]}>{dados.sem_treinos_texto ?? ""}</Text>
        </View>
        {feedback}
      </View>
    );
  }
  const rec = dados.recuperacao;
  return (
    <View style={{ gap: espaco[3] }}>
      <CartaoQuinzena serie={dados.carga} titulo={dados.periodo_texto ?? "Últimos 14 dias"} paraProfessor />

      <Text accessibilityRole="header" style={styles.sobretitulo}>
        Recuperação
      </Text>
      <View testID="recuperacao" style={styles.cartao}>
        {rec.estado === "sem_dados" || rec.noites.length === 0 ? <Text style={styles.texto}>{rec.motivo_texto ?? ""}</Text> : null}
        {rec.noites.map((n, i) => (
          <View key={i} style={[{ gap: espaco[1] }, i > 0 && styles.divisoria]}>
            <Text style={styles.legenda}>{n.data_texto}</Text>
            {n.medidas.map((m) => (
              <View key={m.chave}>
                <View style={styles.linha}>
                  <Text style={styles.texto}>{m.rotulo}</Text>
                  <Text style={styles.valor}>{m.valor_texto ?? ""}</Text>
                </View>
                {m.normal_texto || m.diferenca_texto ? <Text style={styles.legenda}>{[m.normal_texto, m.diferenca_texto].filter(Boolean).join(" · ")}</Text> : null}
              </View>
            ))}
          </View>
        ))}
      </View>

      <Text accessibilityRole="header" style={styles.sobretitulo}>
        Check-ins recentes
      </Text>
      <View testID="checkins-recentes" style={styles.cartao}>
        {dados.checkins_recentes.length === 0 && <Text style={styles.texto}>Nenhum check-in recente.</Text>}
        {dados.checkins_recentes.map((c, i) => {
          const mod = MODALIDADES[c.modalidade];
          const titulo = [c.data_texto, mod?.nome ?? c.modalidade, c.pse_texto].filter(Boolean).join(" · ");
          const atalhos = c.atalhos.map((a) => a.texto).join(", ");
          const detalhe = [c.sensacao_texto, atalhos].filter(Boolean).join(" · ");
          return (
            <Pressable
              key={c.atividade_id}
              testID={`checkin-${c.atividade_id}`}
              accessibilityRole="button"
              accessibilityLabel={`${titulo}. ${detalhe ? `${detalhe}. ` : ""}Abre o treino.`}
              onPress={() => aoAbrirTreino(c.atividade_id)}
              style={comFoco([styles.checkin, i > 0 && styles.divisoria], styles.foco)}
            >
              <Text style={styles.valor}>{titulo}</Text>
              {detalhe ? (
                <View style={styles.estadoLinha}>
                  <MaterialIcons name="check-circle-outline" size={tamanho.iconeMedio} color={tema.cor["texto-2"]} accessible={false} />
                  <Text style={styles.texto}>{detalhe}</Text>
                </View>
              ) : null}
            </Pressable>
          );
        })}
      </View>
      {feedback}
    </View>
  );
}

/** "Feedback para o período" (#773, spec Parte 4, seção 3): dois botões secundários, sem estado (a API não manda "enviado" na ficha). */
function CartaoFeedbackPeriodo({ aoEscrever, styles }: { aoEscrever: (periodo: "semana" | "quinzena") => void; styles: Estilos }) {
  const tema = useTema();
  return (
    <View style={{ gap: espaco[2] }}>
      <Text accessibilityRole="header" style={styles.sobretitulo}>
        FEEDBACK PARA O PERÍODO
      </Text>
      <View testID="botoes-feedback" style={styles.cartao}>
        {(["semana", "quinzena"] as const).map((p) => (
          <Pressable
            key={p}
            testID={`feedback-${p}`}
            accessibilityRole="button"
            accessibilityLabel={`Feedback da ${p}, abre a tela de escrever o feedback da ${p}`}
            onPress={() => aoEscrever(p)}
            style={comFoco([styles.botao, styles.secundario, styles.botaoLinha], styles.foco)}
          >
            <Text style={styles.secundarioTexto}>{`Feedback da ${p}`}</Text>
            <MaterialIcons name="chevron-right" size={tamanho.iconeGrande} color={tema.cor.texto} accessible={false} />
          </Pressable>
        ))}
        <Text style={styles.legenda}>Comenta o que já aconteceu.</Text>
      </View>
    </View>
  );
}

function SecaoTreinos({ professorId, atletaId, opcoes, atualizar, aoAbrirTreino, aoDesfeita, styles }: { professorId: number | null; atletaId: number; opcoes: { baseUrl: string; fetch?: typeof fetch }; atualizar: unknown; aoAbrirTreino: (id: number) => void; aoDesfeita: () => void; styles: Estilos }) {
  const [modalidade, setModalidade] = useState<ModalidadeFiltro | null>(null);
  const [estado, setEstado] = useState<Carga<ItemTreino[]>>({ tipo: "carregando" });
  const [proximo, setProximo] = useState<string | null>(null);
  const [maisOcupado, setMaisOcupado] = useState(false);
  const [falhaMais, setFalhaMais] = useState(false);
  const [tentativa, setTentativa] = useState(0);

  useEffect(() => {
    if (professorId == null) return;
    let vivo = true;
    buscarTreinosDoAluno(professorId, atletaId, { limite: LIMITE, modalidade }, opcoes).then((r) => {
      if (!vivo) return;
      if (r.ok) {
        setProximo(r.dados.proximo ?? null);
        return setEstado({ tipo: "ok", dados: r.dados.itens ?? [] });
      }
      if (conexaoDesfeita(r.erro)) return aoDesfeita();
      setEstado((e) => (e.tipo === "ok" ? e : { tipo: "erro", rede: r.erro.tipo === "rede" }));
    });
    return () => {
      vivo = false;
    };
    // `aoDesfeita` muda a cada render; só a busca depende do filtro, dos ids e das opções.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [professorId, atletaId, modalidade, opcoes, tentativa, atualizar]);

  const verMais = async () => {
    if (!proximo || professorId == null || maisOcupado || estado.tipo !== "ok") return;
    setMaisOcupado(true);
    setFalhaMais(false);
    const r = await buscarTreinosDoAluno(professorId, atletaId, { limite: LIMITE, modalidade, antesDe: proximo }, opcoes);
    setMaisOcupado(false);
    if (!r.ok) return conexaoDesfeita(r.erro) ? aoDesfeita() : setFalhaMais(true);
    setProximo(r.dados.proximo ?? null);
    setEstado((e) => (e.tipo === "ok" ? { tipo: "ok", dados: [...e.dados, ...(r.dados.itens ?? [])] } : e));
  };

  return (
    <View testID="secao-treinos" style={{ gap: espaco[3] }}>
      <View style={styles.chips}>
        {CHIPS.map((c) => {
          const ativo = c.valor === modalidade;
          return (
            <Pressable
              key={c.texto}
              testID={`chip-${c.valor ?? "todos"}`}
              accessibilityRole="button"
              accessibilityState={{ selected: ativo }}
              onPress={() => {
                setEstado({ tipo: "carregando" });
                setModalidade(c.valor);
              }}
              style={comFoco([styles.chip, ativo && styles.chipAtivo], styles.foco)}
            >
              <Text style={[styles.chipTexto, ativo && styles.chipTextoAtivo]}>{c.texto}</Text>
            </Pressable>
          );
        })}
      </View>
      {estado.tipo === "carregando" && <EsqueletoPendentes />}
      {estado.tipo === "erro" && (
        <View testID="treinos-erro" style={styles.estado}>
          <Text accessibilityRole="alert" style={[styles.texto, { textAlign: "center" }]}>
            {estado.rede ? "Não foi possível falar com o servidor" : "Não foi possível carregar. Tente de novo mais tarde."}
          </Text>
          <Pressable testID="treinos-tentar" accessibilityRole="button" onPress={() => (setEstado({ tipo: "carregando" }), setTentativa((n) => n + 1))} style={comFoco([styles.botao, styles.primario], styles.foco)}>
            <Text style={styles.primarioTexto}>Tentar de novo</Text>
          </Pressable>
        </View>
      )}
      {estado.tipo === "ok" && estado.dados.length === 0 && (
        <Text testID="treinos-vazio" style={styles.texto}>
          Nenhum treino com esses filtros.
        </Text>
      )}
      {estado.tipo === "ok" && estado.dados.map((item) => <CartaoTreino key={item.atividade_id} item={item} aoAbrir={() => aoAbrirTreino(item.atividade_id)} />)}
      {falhaMais && <Faixa tipo="erro" testID="faixa-mais" texto="Não foi possível carregar mais. Tente de novo." />}
      {estado.tipo === "ok" && proximo && (
        <Pressable testID="ver-mais" accessibilityRole="button" onPress={verMais} style={comFoco([styles.botao, styles.secundario], styles.foco)}>
          <Text style={styles.secundarioTexto}>{maisOcupado ? "Carregando..." : "Ver mais"}</Text>
        </Pressable>
      )}
    </View>
  );
}

function SecaoSemana({ professorId, atletaId, nome, opcoes, aoDesfeita, styles }: { professorId: number | null; atletaId: number; nome: string; opcoes: { baseUrl: string; fetch?: typeof fetch }; aoDesfeita: () => void; styles: Estilos }) {
  const [estado, setEstado] = useState<Carga<SemanaDoAluno>>({ tipo: "carregando" });
  const [tentativa, setTentativa] = useState(0);
  useEffect(() => {
    if (professorId == null) return;
    let vivo = true;
    buscarSemanaDoAluno(professorId, atletaId, opcoes).then((r) => {
      if (!vivo) return;
      if (r.ok) return setEstado({ tipo: "ok", dados: r.dados });
      if (conexaoDesfeita(r.erro)) return aoDesfeita();
      setEstado({ tipo: "erro", rede: r.erro.tipo === "rede" });
    });
    return () => {
      vivo = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [professorId, atletaId, opcoes, tentativa]);

  return (
    <View testID="secao-semana" style={{ gap: espaco[3] }}>
      {estado.tipo === "carregando" && <EsqueletoPendentes />}
      {estado.tipo === "erro" && (
        <View testID="semana-erro" style={styles.estado}>
          <Text accessibilityRole="alert" style={[styles.texto, { textAlign: "center" }]}>
            {estado.rede ? "Não foi possível falar com o servidor" : "Não foi possível carregar. Tente de novo mais tarde."}
          </Text>
          <Pressable testID="semana-tentar" accessibilityRole="button" onPress={() => (setEstado({ tipo: "carregando" }), setTentativa((n) => n + 1))} style={comFoco([styles.botao, styles.primario], styles.foco)}>
            <Text style={styles.primarioTexto}>Tentar de novo</Text>
          </Pressable>
        </View>
      )}
      {estado.tipo === "ok" && !estado.dados.vigente && (
        <Text testID="semana-vazia" style={styles.texto}>{`${nome.split(/\s+/)[0]} ainda não montou a semana-padrão.`}</Text>
      )}
      {estado.tipo === "ok" && estado.dados.vigente && (
        <>
          {estado.dados.atualizada_texto ? <Text testID="semana-atualizada" style={styles.legenda}>{estado.dados.atualizada_texto}</Text> : null}
          <View testID="semana-itens" style={styles.cartao}>
            {estado.dados.vigente.itens.map((it, i) => {
              const mod = MODALIDADES[it.modalidade];
              const tipo = it.tipo_treino ? TIPOS[it.tipo_treino] : null;
              return (
                <View key={i} style={[styles.linha, i > 0 && styles.divisoria]}>
                  <Text style={styles.valor}>{it.dia_semana_texto}</Text>
                  <Text style={styles.texto}>{[mod?.nome ?? it.modalidade, tipo].filter(Boolean).join(" · ")}</Text>
                </View>
              );
            })}
          </View>
        </>
      )}
    </View>
  );
}

function criarEstilos({ cor }: Tema, margem: number) {
  return StyleSheet.create({
    container: { padding: margem, alignItems: "center" },
    coluna: { width: "100%", maxWidth: larguraConteudoMax, gap: espaco[3] },
    barra: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
    voltar: { minHeight: tamanho.botaoAltura, flexDirection: "row", alignItems: "center", gap: espaco[1] },
    voltarTexto: { ...fonte.botao, color: cor.link },
    mais: { minWidth: tamanho.botaoAltura, minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center" },
    menu: { alignSelf: "flex-end", backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.bloco },
    menuItem: { minHeight: tamanho.botaoAltura, paddingHorizontal: espaco[4], justifyContent: "center" },
    menuTexto: { ...fonte.corpo, color: cor.texto },
    titulo: { ...fonte["titulo-tela"], color: cor.texto },
    legenda: { ...fonte.rotulo, color: cor["texto-2"] },
    texto: { ...fonte.corpo, color: cor["texto-2"] },
    valor: { ...fonte["corpo-forte"], color: cor.texto, flexShrink: 1 },
    sobretitulo: { ...fonte.sobretitulo, color: cor["texto-2"], textTransform: "uppercase" },
    estado: { alignItems: "center", gap: espaco[3], paddingVertical: espaco[5] },
    estadoTitulo: { ...fonte["titulo-secao"], color: cor.texto, textAlign: "center" },
    estadoLinha: { flexDirection: "row", alignItems: "center", gap: espaco[2], flexWrap: "wrap" },
    cartao: { backgroundColor: cor.superficie, borderWidth: borda.fina, borderColor: cor.borda, borderRadius: raio.cartao, padding: espaco[4], gap: espaco[2] },
    divisoria: { borderTopWidth: borda.fina, borderTopColor: cor.borda, paddingTop: espaco[2] },
    linha: { flexDirection: "row", justifyContent: "space-between", gap: espaco[3] },
    checkin: { minHeight: 56, gap: espaco[1], justifyContent: "center" },
    segmentado: { flexDirection: "row", backgroundColor: cor["superficie-2"], borderRadius: raio.botao, padding: 2 },
    aba: { flex: 1, minHeight: tamanho.alvoMinimo, alignItems: "center", justifyContent: "center", borderRadius: raio.botao },
    abaAtiva: { backgroundColor: cor.marca },
    abaTexto: { ...fonte.botao, color: cor["texto-2"] },
    abaTextoAtiva: { color: cor["sobre-marca"] },
    chips: { flexDirection: "row", flexWrap: "wrap", gap: espaco[2] },
    chip: { minHeight: tamanho.alvoMinimo, paddingHorizontal: espaco[3], borderRadius: raio.pilula, borderWidth: borda.fina, borderColor: cor["borda-forte"], alignItems: "center", justifyContent: "center" },
    chipAtivo: { backgroundColor: cor.marca, borderColor: cor.marca },
    chipTexto: { ...fonte.botao, color: cor.texto },
    chipTextoAtivo: { color: cor["sobre-marca"] },
    botao: { minHeight: tamanho.botaoAltura, alignItems: "center", justifyContent: "center", borderRadius: raio.botao, paddingHorizontal: espaco[4] },
    primario: { backgroundColor: cor.botao },
    primarioTexto: { ...fonte.botao, color: cor["sobre-botao"] },
    botaoLinha: { flexDirection: "row", justifyContent: "space-between", alignSelf: "stretch" },
    secundario: { borderWidth: borda.fina, borderColor: cor["borda-forte"], backgroundColor: cor.superficie },
    secundarioTexto: { ...fonte.botao, color: cor.texto },
    foco: { outlineWidth: borda.foco, outlineStyle: "solid", outlineColor: cor.foco, outlineOffset: 2 },
  });
}
