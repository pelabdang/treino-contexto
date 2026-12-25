// CommonJS (e não .mjs) para o Jest carregar sem flag. Parte pura do comando de capturas (#418): lista de rotas, tamanhos, temas, nomes de arquivo e
// resolução de rota do servidor estático. Testada em __tests__/capturas.test.ts.
const { existsSync, statSync } = require("node:fs");
const { join, normalize, sep } = require("node:path");

// Só dado sintético da API falsa (scripts/api-falsa.mjs). Os ids vêm do cabeçalho daquele arquivo.
// Acesso (#502): o app só abre com sessão. Cada captura começa com um acesso sintético já guardado em sessionStorage (ver ACESSOS), sem passar
// pela tela de entrar: `acesso: null` abre sem acesso; sem o campo, a caixa do dia usa o professor 1 e as demais telas o atleta 1.
// `soCarregar` não espera a rede ficar ociosa (para ver um estado de carregando que dura segundos). `preencher` digita nos campos (testID, texto) antes dos `clicar`; `preencherDepois` e `clicarDepois` fazem o mesmo depois deles.
const SENHA_SINTETICA = "senha-sintetica-123";
const ACESSOS = {
  atleta: "token-sintetico-atleta-1",
  professor: "token-sintetico-professor-1",
  expirado: "token-sintetico-expirado", // a API falsa responde sempre 401
  trocar: "token-sintetico-trocar", // atleta 1 com a troca de senha obrigatória
  // Atletas de teste do consentimento (ver api-falsa.mjs): 2 sem vínculos, 23 GET derruba, 24 PUT dá 409, 25 PUT derruba, 27 GET dá 500.
  atleta2: "token-sintetico-atleta-2",
  atleta23: "token-sintetico-atleta-23",
  atleta24: "token-sintetico-atleta-24",
  atleta25: "token-sintetico-atleta-25",
  atleta27: "token-sintetico-atleta-27",
  // Lista de treinos: 2 vazia, 28 responde 500, 29 derruba a conexão, 30 erra na segunda página.
  atleta28: "token-sintetico-atleta-28",
  atleta29: "token-sintetico-atleta-29",
  atleta30: "token-sintetico-atleta-30",
  // Início v3: 21 quinzena aprendendo, 22 quinzena responde 500.
  atleta21: "token-sintetico-atleta-21",
  atleta22: "token-sintetico-atleta-22",
  // Evolução v1: 2 sem séries, 29 derruba o catálogo, 31 pace aprendendo (sem faixa), 32 a série responde 500.
  atleta31: "token-sintetico-atleta-31",
  atleta32: "token-sintetico-atleta-32",
  // Início v4: 33 só o cartão da melhor marca, 34 a busca dos cartões responde 500 (a seção some em silêncio).
  atleta33: "token-sintetico-atleta-33",
  atleta34: "token-sintetico-atleta-34",
  // Chat (#600): 35 limite de perguntas com espere_texto, 36 limite sem espere_texto (só o detail), 37 derruba a conexão ao perguntar.
  atleta35: "token-sintetico-atleta-35",
  atleta36: "token-sintetico-atleta-36",
  atleta37: "token-sintetico-atleta-37",
  // Início v5: o atleta 7 não tem check-in pendente (check-ins em dia).
  atleta7: "token-sintetico-atleta-7",
  // Resumos do atleta (#774): 11 e 12 têm cartão no Início; 13 pedido dá 429, 14 indisponível, 15 erro 500; 2 sem resumos; 28 a lista dá 500; 29 derruba a conexão; 39 demora 6 s.
  atleta11: "token-sintetico-atleta-11",
  atleta12: "token-sintetico-atleta-12",
  atleta13: "token-sintetico-atleta-13",
  atleta14: "token-sintetico-atleta-14",
  atleta15: "token-sintetico-atleta-15",
  // Conexões (#665): 41 dois professores ativos, 42 três, 43 o GET dá 500, 44 o GET derruba a conexão, 45 o DELETE derruba a conexão, 46 o DELETE dá 500.
  atleta41: "token-sintetico-atleta-41",
  atleta42: "token-sintetico-atleta-42",
  atleta43: "token-sintetico-atleta-43",
  atleta44: "token-sintetico-atleta-44",
  atleta45: "token-sintetico-atleta-45",
  atleta46: "token-sintetico-atleta-46",
  atleta47: "token-sintetico-atleta-47", // Carlos ativo e Renata com o termo desatualizado
  // Convidar aluno (#667): 2 limite de 20 abertos, 3 limite por hora, 4 responde 500, 5 resposta sem o código, 6 derruba a conexão.
  professor2: "token-sintetico-professor-2",
  professor3: "token-sintetico-professor-3",
  professor4: "token-sintetico-professor-4",
  professor5: "token-sintetico-professor-5",
  professor6: "token-sintetico-professor-6",
  // Perguntas prontas da API (#629): 38 a rota dá 500 (plano B), 39 demora 6 s (esqueletos), 40 a avaliação dá 500.
  atleta38: "token-sintetico-atleta-38",
  atleta39: "token-sintetico-atleta-39",
  atleta40: "token-sintetico-atleta-40",
  // Check-in (#299): 10 o PUT responde 422 genérico (erro ao confirmar com a sugestão do Garmin, #794).
  atleta10: "token-sintetico-atleta-10",
};
const TEXTO_720 = "a".repeat(720); // acima do limite de 700 da API falsa
const TEXTO_900 = "a".repeat(900); // 90% do limite de 1.000 do período
const TEXTO_1000 = "a".repeat(1000); // no limite
const TEXTO_1020 = "a".repeat(1020); // 20 acima
const ENTRAR_ANA = [["campo-email", "atleta1@exemplo.com"], ["campo-senha", SENHA_SINTETICA]];
const TROCAR_OK = [["campo-senha-atual", SENHA_SINTETICA], ["campo-senha-nova", "outra-senha-sintetica"], ["campo-senha-repetida", "outra-senha-sintetica"]];
const ROTAS = [
  { nome: "treino-pronto", caminho: "/treino/107" }, // check-in feito, feedback pronto, carga pela PSE
  // Atleta na ADR 0019 (#759; ids em scripts/api-falsa-feedback.mjs).
  { nome: "atleta-feedback-ia-gerado", caminho: "/treino/107", clicar: ["?gerar-feedback-ia"] }, // "?": a API falsa lembra o pedido
  { nome: "atleta-feedback-editado", caminho: "/treino/111" },
  { nome: "atleta-feedback-dois-professores", caminho: "/treino/113" },
  { nome: "atleta-feedback-sem-professor", caminho: "/treino/101" },
  { nome: "atleta-feedback-indisponivel", caminho: "/treino/114", clicar: ["gerar-feedback-ia"] },
  { nome: "atleta-feedback-limite", caminho: "/treino/115", clicar: ["gerar-feedback-ia"] },
  // Resumos do atleta (#774; ids e períodos em scripts/api-falsa-resumos.js). Uma rota por estado da spec; os acessos 11 a 15 têm o `resumo_novo` do Início.
  // "?": a API falsa lembra o pedido, então a segunda captura já abre com o texto da IA (o mesmo resultado).
  { nome: "resumo-inicio-professor", caminho: "/", acesso: "atleta11" }, // cartão "Ler resumo"
  { nome: "resumo-inicio-ia", caminho: "/", acesso: "atleta12" }, // cartão com o botão "Gerar feedback da IA"
  { nome: "resumo-inicio-ia-pedido", caminho: "/resumos/semana/2026-12-07?gerar=1", acesso: "atleta12" }, // aberto pelo botão do cartão: o pedido sai ao abrir
  { nome: "resumo-inicio-ia-limite", caminho: "/resumos/semana/2026-12-07?gerar=1", acesso: "atleta13" }, // 429
  { nome: "resumo-inicio-ia-indisponivel", caminho: "/resumos/semana/2026-12-07?gerar=1", acesso: "atleta14" },
  { nome: "resumo-inicio-ia-erro", caminho: "/resumos/semana/2026-12-07?gerar=1", acesso: "atleta15" }, // 500: o cartão continua no Início
  { nome: "resumo-conta", caminho: "/conta" }, // a linha "Resumos"
  { nome: "resumos-lista", caminho: "/resumos" },
  { nome: "resumos-vazio", caminho: "/resumos", acesso: "atleta2" },
  { nome: "resumos-erro", caminho: "/resumos", acesso: "atleta28" },
  { nome: "resumos-sem-internet", caminho: "/resumos", acesso: "atleta29" },
  { nome: "resumos-carregando", caminho: "/resumos", acesso: "atleta39", soCarregar: true, esperarPor: "estado-carregando" },
  { nome: "resumo-quinzena-ia-gerado", caminho: "/resumos/quinzena/2026-11-30", clicar: ["?gerar-feedback-ia"] }, // o toque no botão da IA; o professor segue em cima
  { nome: "resumo-quinzena-antes-do-toque", caminho: "/resumos/quinzena/2026-11-30", acesso: "atleta11" },
  { nome: "resumo-semana-editado", caminho: "/resumos/semana/2026-12-07" }, // "editado em"
  { nome: "resumo-sem-treino", caminho: "/resumos/semana/2026-11-23" }, // frase da API, sem botão; o texto do professor fica
  { nome: "resumo-ia-pronta", caminho: "/resumos/semana/2026-11-16" }, // só "Da IA", sem botão
  { nome: "resumo-desatualizado", caminho: "/resumos/semana/2026-11-09" }, // sem o texto antigo; o botão volta
  { nome: "resumo-sem-professor", caminho: "/resumos/semana/2026-11-02" }, // convite e botão
  { nome: "resumo-indisponivel", caminho: "/resumos/semana/2026-11-02", clicar: ["gerar-feedback-ia"] },
  { nome: "resumo-limite", caminho: "/resumos/semana/2026-10-26", clicar: ["gerar-feedback-ia"] }, // 429 com a frase de espera
  { nome: "resumo-so-professor-frase-longa", caminho: "/resumos/quinzena/2025-12-29" }, // fora da janela, sem botão; o período mais longo (31 caracteres)
  { nome: "resumo-nao-encontrado", caminho: "/resumos/semana/2026-01-05" }, // 404
  { nome: "treino-pronto-clima", caminho: "/treino/107", rolarAoFim: true }, // rola até o fim: o cartão Clima (último) aparece inteiro
  { nome: "treino-feedback-pendente", caminho: "/treino/112" },
  { nome: "treino-feedback-desatualizado", caminho: "/treino/113" },
  { nome: "treino-feedback-indisponivel", caminho: "/treino/114" },
  { nome: "treino-sem-checkin", caminho: "/treino/101" },
  { nome: "treino-prazo-vencido", caminho: "/treino/108" },
  { nome: "treino-carga-sem-fc", caminho: "/treino/106" }, // carga sem_carga com o motivo; forma calculada com treino sem carga no dia
  { nome: "treino-forma-aprendendo", caminho: "/treino/108" }, // carga calculada; forma aprendendo (sem CTL, ATL, TSB)
  { nome: "treino-carga-pendente", caminho: "/treino/109" },
  { nome: "treino-normal-fora", caminho: "/treino/101" }, // linha_base@4: pace e carga por hora fora do normal, FC dentro
  { nome: "treino-normal-aprendendo", caminho: "/treino/108" }, // uma métrica aprendendo e outra sem dado
  { nome: "treino-normal-sem-tipo", caminho: "/treino/112" }, // aviso neutro com o texto da API
  { nome: "treino-normal-multiesporte", caminho: "/treino/110" }, // sem o cartão
  { nome: "treino-esforcos-ciclismo", caminho: "/treino/109" }, // velocidade no lugar do pace
  { nome: "treino-esforcos-muitos", caminho: "/treino/130" }, // 12 esforços: mostra 8 e "Ver todos"
  { nome: "checkin-pergunta1", caminho: "/checkin/101" },
  // Sugestão do Garmin (#794, desenho em docs/design/telas/checkin.md; ids 140 a 143 da API falsa).
  { nome: "checkin-garmin", caminho: "/checkin/140" }, // PSE 7 e sensação Bem, as duas marcadas "do Garmin"
  { nome: "checkin-garmin-so-pse", caminho: "/checkin/141" }, // a sensação abre aberta
  { nome: "checkin-garmin-so-sensacao", caminho: "/checkin/142" }, // a PSE abre aberta
  { nome: "checkin-garmin-pronto", caminho: "/checkin/140", clicar: ["nada-a-relatar"] }, // Confirmar ligado, nada gravado
  { nome: "checkin-garmin-mudou", caminho: "/checkin/140", clicar: ["mudar-pse", "pse-5"] }, // a marca da PSE some, a da sensação fica
  { nome: "checkin-garmin-folha", caminho: "/checkin/140", clicar: ["mudar-pse"] },
  { nome: "checkin-garmin-sem-texto", caminho: "/checkin/143" }, // `texto` vazio: sem marca, valor preenchido
  { nome: "checkin-garmin-erro", caminho: "/checkin/140", acesso: "atleta10", clicar: ["nada-a-relatar", "confirmar-checkin"] }, // 422: respostas e marcas ficam
  // Caixa do dia do professor (#426). O professor vem do acesso sintético da captura (professor 1, ver ACESSOS). `clicar` abre linhas
  // do acordeão (testID) antes da captura; `simular` troca a resposta da caixa no navegador (ver SIMULACOES), sem outro export.
  { nome: "caixa-do-dia", caminho: "/caixa-do-dia" },
  { nome: "caixa-do-dia-detalhe", caminho: "/caixa-do-dia", clicar: ["treino-501", "treino-novo-512"] }, // observação só com o texto marcador
  { nome: "caixa-do-dia-sem-alunos", caminho: "/caixa-do-dia", simular: "vazio" },
  { nome: "caixa-do-dia-sem-motivo", caminho: "/caixa-do-dia", simular: "sem-motivo" },
  { nome: "caixa-do-dia-erro-rede", caminho: "/caixa-do-dia", simular: "rede" },
  { nome: "caixa-do-dia-404", caminho: "/caixa-do-dia", simular: "404" },
  // Lote (#427): `rolarAoFim` rola a lista até o fim (o último cartão tem de caber inteiro acima da barra); `teclar` aperta teclas (anel de foco por teclado); as demais abrem a folha, selecionam e salvam.
  { nome: "caixa-do-dia-foco", caminho: "/caixa-do-dia", teclar: ["Tab", "Tab"] },
  { nome: "caixa-do-dia-selecao", caminho: "/caixa-do-dia", clicar: ["selecionar-511", "mudar-tipo-512", "tipo-longo"], rolarAoFim: true },
  { nome: "caixa-do-dia-folha", caminho: "/caixa-do-dia", clicar: ["selecionar-511", "mudar-tipo-512"] },
  { nome: "caixa-do-dia-salvando", caminho: "/caixa-do-dia", simular: "salvando", clicar: ["selecionar-511", "selecionar-512", "salvar-lote"] },
  { nome: "caixa-do-dia-lote-erro", caminho: "/caixa-do-dia", simular: "lote-erro", clicar: ["selecionar-511", "selecionar-512", "salvar-lote"] },
  { nome: "caixa-do-dia-lote-salvo", caminho: "/caixa-do-dia", simular: "lote-salvo", clicar: ["selecionar-511", "mudar-tipo-512", "tipo-longo", "salvar-lote"] },
  // Entrar, sair, trocar a senha e acesso expirado (#502, spec docs/design/telas/entrar.md).
  { nome: "entrar", caminho: "/entrar", acesso: null },
  { nome: "entrar-preenchido", caminho: "/entrar", acesso: null, preencher: ENTRAR_ANA },
  { nome: "entrar-senha-visivel", caminho: "/entrar", acesso: null, preencher: ENTRAR_ANA, clicar: ["campo-senha-ver"] },
  { nome: "entrar-entrando", caminho: "/entrar", acesso: null, simular: "entrando", preencher: ENTRAR_ANA, clicar: ["botao-entrar"] },
  { nome: "entrar-erro-401", caminho: "/entrar", acesso: null, preencher: [["campo-email", "atleta1@exemplo.com"], ["campo-senha", "senha-errada-sintetica"]], clicar: ["botao-entrar"] },
  { nome: "entrar-muitas-tentativas", caminho: "/entrar", acesso: null, preencher: [["campo-email", "muitas@exemplo.com"], ["campo-senha", "qualquer-sintetica"]], clicar: ["botao-entrar"] },
  { nome: "entrar-sem-rede", caminho: "/entrar", acesso: null, simular: "entrar-rede", preencher: ENTRAR_ANA, clicar: ["botao-entrar"] },
  { nome: "entrar-erro-servidor", caminho: "/entrar", acesso: null, preencher: [["campo-email", "servidor@exemplo.com"], ["campo-senha", "qualquer-sintetica"]], clicar: ["botao-entrar"] },
  { nome: "entrar-expirou", caminho: "/treino/101", acesso: "expirado" },
  { nome: "acesso-verificando", caminho: "/", simular: "verificar-pendurado" },
  { nome: "acesso-sem-rede", caminho: "/", simular: "verificar-rede" },
  { nome: "trocar-senha-primeiro-acesso", caminho: "/", acesso: "trocar" },
  { nome: "trocar-senha", caminho: "/trocar-senha" },
  { nome: "trocar-senha-preenchida", caminho: "/trocar-senha", preencher: TROCAR_OK },
  { nome: "trocar-senha-diferentes", caminho: "/trocar-senha", preencher: [["campo-senha-atual", SENHA_SINTETICA], ["campo-senha-nova", "outra-senha-sintetica"], ["campo-senha-repetida", "outra-senha-diferente"]], clicar: ["botao-salvar"] },
  { nome: "trocar-senha-atual-errada", caminho: "/trocar-senha", preencher: [["campo-senha-atual", "senha-errada-sintetica"], ["campo-senha-nova", "outra-senha-sintetica"], ["campo-senha-repetida", "outra-senha-sintetica"]], clicar: ["botao-salvar"] },
  { nome: "trocar-senha-nova-invalida", caminho: "/trocar-senha", preencher: [["campo-senha-atual", SENHA_SINTETICA], ["campo-senha-nova", "curta"], ["campo-senha-repetida", "curta"]], clicar: ["botao-salvar"] },
  { nome: "trocar-senha-salva", caminho: "/trocar-senha", simular: "troca-ok", preencher: TROCAR_OK, clicar: ["botao-salvar"] },
  // Navegação por abas (UX, auditoria da Lia): barra na base (390) e menu lateral (1280). Início e Evolução mostram os tiros de 1 km.
  // Início v5 (#627, spec inicio-v5-direcoes): atleta 1 tem pendências; atleta 7 está em dia; atleta 2 não tem treinos.
  { nome: "inicio-v5-pendente", caminho: "/" },
  { nome: "inicio-v5-pendente-fim", caminho: "/", rolarAoFim: true },
  { nome: "inicio-v5-em-dia", caminho: "/", acesso: "atleta7" },
  { nome: "inicio-v5-em-dia-fim", caminho: "/", acesso: "atleta7", rolarAoFim: true },
  { nome: "inicio-v5-prontas-carregando", caminho: "/", acesso: "atleta39", soCarregar: true },
  { nome: "inicio-v5-vazio", caminho: "/", acesso: "atleta2" },
  { nome: "inicio-v3", caminho: "/" },
  { nome: "inicio-v4-numeros", caminho: "/" }, // a seção "Seus números" com os cinco cartões
  { nome: "inicio-v4-um-cartao", caminho: "/", acesso: "atleta33" },
  { nome: "inicio-v4-sem-cartoes", caminho: "/", acesso: "atleta2" }, // atleta 2: sem treinos nem cartões
  { nome: "inicio-v4-erro-cartoes", caminho: "/", acesso: "atleta34" }, // a seção some em silêncio
  { nome: "inicio-v3-aprendendo", caminho: "/", acesso: "atleta21" },
  { nome: "inicio-v3-erro-quinzena", caminho: "/", acesso: "atleta22" },
  { nome: "inicio-v3-vazio", caminho: "/", acesso: "atleta2" },
  { nome: "aba-treinos", caminho: "/treinos" },
  { nome: "aba-treinos-modalidade", caminho: "/treinos", clicar: ["chip-natacao"] },
  // Check-in de treino antigo, sem prazo (#727, desenho no docs/design/telas/checkin.md): linha na aba Treinos, lista "Sem check-in" paginada e treino antigo.
  { nome: "sem-prazo-aba-treinos", caminho: "/treinos" },
  { nome: "sem-prazo-lista", caminho: "/checkins-pendentes" },
  { nome: "sem-prazo-lista-mais", caminho: "/checkins-pendentes", clicar: ["mostrar-mais"] },
  { nome: "sem-prazo-lista-vazia", caminho: "/checkins-pendentes", acesso: "atleta7" },
  { nome: "sem-prazo-treino-antigo", caminho: "/treino/108" },
  { nome: "sem-prazo-pergunta1", caminho: "/checkin/108" },
  { nome: "aba-treinos-sem-checkin", caminho: "/treinos?filtro=sem-checkin" },
  { nome: "aba-treinos-fim", caminho: "/treinos", clicar: ["chip-sem-checkin"] }, // 3 pendentes: lista curta, com "Esses são todos os seus treinos."
  { nome: "aba-treinos-vazio", caminho: "/treinos", acesso: "atleta2" },
  { nome: "aba-treinos-erro", caminho: "/treinos", acesso: "atleta28" },
  { nome: "aba-treinos-mais-erro", caminho: "/treinos", acesso: "atleta30", rolarAoFim: true }, // a 2ª página falha: "Não foi possível carregar mais treinos."
  { nome: "aba-treinos-erro-rede", caminho: "/treinos", acesso: "atleta29" },
  { nome: "aba-evolucao", caminho: "/evolucao" }, // Evolução v1: série padrão (pace dos treinos leves, 12 semanas)
  { nome: "evolucao-ponto", caminho: "/evolucao", clicar: ["ponto-5"] }, // detalhe do ponto fora do normal e "Abrir treino"
  { nome: "evolucao-seletor", caminho: "/evolucao", clicar: ["?abrir-seletor"] }, // folha com os grupos; uma série cinza com o motivo
  { nome: "evolucao-volume-6m", caminho: "/evolucao", clicar: ["?abrir-seletor", "serie-corrida.volume_km", "periodo-6m"] },
  { nome: "evolucao-aprendendo", caminho: "/evolucao", acesso: "atleta31" },
  { nome: "evolucao-sem-series", caminho: "/evolucao", acesso: "atleta2" },
  { nome: "evolucao-erro-catalogo", caminho: "/evolucao", acesso: "atleta29" },
  { nome: "evolucao-erro-serie", caminho: "/evolucao", acesso: "atleta32" },
  { nome: "evolucao-indisponivel", caminho: "/evolucao", clicar: ["?abrir-seletor", "serie-corrida.tiros"] },
  // Chat "Pergunte ao seu treino" (#600, spec docs/design/telas/chat.md). Gatilhos da API falsa: "receita" = fora do tema, "mude" = pedido de mudança,
  // "quebrar" = erro, "reprovar" = reprovada, "demorar" = só responde depois de 40 s (`avancarMs` adianta o relógio da página para ver a espera longa).
  // A lista e o apagar vêm primeiro: as perguntas das outras capturas entram na mesma conversa em memória da API falsa.
  { nome: "chat-conversa", caminho: "/chat/101" },
  { nome: "chat-conversas", caminho: "/chat/conversas" },
  { nome: "chat-apagar", caminho: "/chat/conversas", clicar: ["mais-101", "apagar-101"] },
  { nome: "chat-comeco", caminho: "/chat" },
  { nome: "chat-prontas-carregando", caminho: "/chat", acesso: "atleta39", soCarregar: true },
  { nome: "chat-prontas-plano-b", caminho: "/chat", acesso: "atleta38" },
  { nome: "chat-resposta-gostei", caminho: "/chat", clicar: ["pergunta-pronta-0", "chat-gostei"] },
  { nome: "chat-resposta-avaliar-erro", caminho: "/chat", acesso: "atleta40", clicar: ["pergunta-pronta-0", "chat-nao-gostei"] },
  { nome: "chat-sem-treinos", caminho: "/chat", acesso: "atleta2" },
  { nome: "chat-resposta", caminho: "/chat", clicar: ["pergunta-pronta-0"] },
  { nome: "chat-pensando", caminho: "/chat", preencher: [["chat-campo", "Quanto demorar para responder?"]], clicar: ["chat-enviar"] },
  { nome: "chat-pensando-longo", caminho: "/chat", preencher: [["chat-campo", "Quanto demorar para responder?"]], clicar: ["chat-enviar"], avancarMs: 26000 },
  { nome: "chat-recusa-fora-do-tema", caminho: "/chat", preencher: [["chat-campo", "Me dá uma receita de bolo"]], clicar: ["chat-enviar"] },
  { nome: "chat-recusa-pedido-de-mudanca", caminho: "/chat", preencher: [["chat-campo", "Mude o meu treino de amanhã"]], clicar: ["chat-enviar"] },
  { nome: "chat-erro", caminho: "/chat", preencher: [["chat-campo", "Vai quebrar?"]], clicar: ["chat-enviar"] },
  { nome: "chat-reprovada", caminho: "/chat", preencher: [["chat-campo", "Vai reprovar?"]], clicar: ["chat-enviar"] },
  { nome: "chat-limite", caminho: "/chat", acesso: "atleta35", preencher: [["chat-campo", "Como foi minha semana?"]], clicar: ["chat-enviar"] },
  { nome: "chat-limite-sem-texto-pronto", caminho: "/chat", acesso: "atleta36", preencher: [["chat-campo", "Como foi minha semana?"]], clicar: ["chat-enviar"] },
  { nome: "chat-sem-rede", caminho: "/chat", acesso: "atleta37", preencher: [["chat-campo", "Como foi minha semana?"]], clicar: ["chat-enviar"] },
  { nome: "chat-conversa-nao-encontrada", caminho: "/chat/999" },
  { nome: "aba-conta", caminho: "/conta" }, // atleta 1 tem pedido antigo de professor: selo na aba e no item Conexões
  { nome: "aba-conta-sem-pedido", caminho: "/conta", acesso: "atleta2" },
  { nome: "aba-conta-professor", caminho: "/conta", acesso: "professor" },
  { nome: "aba-caixa-do-dia", caminho: "/caixa-do-dia" },
  // Convidar aluno (#667, spec docs/design/telas/professor-e-conexoes.md). Professores de teste do cabeçalho de api-falsa.mjs (o código gerado é sintético).
  { nome: "convidar", caminho: "/alunos/convidar", acesso: "professor" },
  { nome: "convidar-nome", caminho: "/alunos/convidar", acesso: "professor", preencher: [["campo-nome", "Ana"]] },
  { nome: "convidar-codigo", caminho: "/alunos/convidar", acesso: "professor", preencher: [["campo-nome", "Ana"]], clicar: ["gerar"] },
  { nome: "convidar-codigo-copiado", caminho: "/alunos/convidar", acesso: "professor", clicar: ["gerar", "copiar"] },
  { nome: "convidar-limite-abertos", caminho: "/alunos/convidar", acesso: "professor2", clicar: ["gerar"] },
  { nome: "convidar-limite-por-hora", caminho: "/alunos/convidar", acesso: "professor3", clicar: ["gerar"] },
  { nome: "convidar-erro", caminho: "/alunos/convidar", acesso: "professor4", clicar: ["gerar"] },
  { nome: "convidar-resposta-perdida", caminho: "/alunos/convidar", acesso: "professor5", clicar: ["gerar"] },
  { nome: "convidar-sem-rede", caminho: "/alunos/convidar", acesso: "professor6", clicar: ["gerar"] },
  // Alunos do professor (#666, spec docs/design/telas/professor-e-conexoes.md). Professores de teste do cabeçalho de api-falsa.mjs.
  { nome: "alunos", caminho: "/alunos", acesso: "professor" },
  // Ficha do aluno (#708, spec docs/design/telas/professor-e-conexoes.md): professor 1, alunos 101 (tudo), 102 (sem treinos), 103 (conexão desfeita), 104 (erro).
  { nome: "ficha", caminho: "/alunos/101", acesso: "professor" },
  { nome: "ficha-treinos", caminho: "/alunos/101", acesso: "professor", clicar: ["secao-treinos"] },
  { nome: "ficha-semana", caminho: "/alunos/101", acesso: "professor", clicar: ["secao-semana"] },
  { nome: "ficha-menu", caminho: "/alunos/101", acesso: "professor", clicar: ["mais"] },
  { nome: "ficha-desfazer", caminho: "/alunos/101", acesso: "professor", clicar: ["mais", "desfazer-conexao"] },
  { nome: "ficha-sem-treinos", caminho: "/alunos/102", acesso: "professor" },
  { nome: "ficha-conexao-desfeita", caminho: "/alunos/103", acesso: "professor" },
  { nome: "ficha-erro", caminho: "/alunos/104", acesso: "professor" },
  // Chat do professor sobre o aluno (#709): abre pela ficha (o nome do aluno só existe em memória, nunca no endereço).
  { nome: "chat-professor", caminho: "/alunos/101", acesso: "professor", clicar: ["perguntar"] },
  { nome: "chat-professor-resposta", caminho: "/alunos/101", acesso: "professor", clicar: ["perguntar", "pergunta-pronta-0"] },
  { nome: "chat-professor-conversas", caminho: "/alunos/101", acesso: "professor", clicar: ["perguntar", "chat-conversas"] },
  { nome: "chat-professor-desfeita", caminho: "/alunos/103/chat", acesso: "professor" },
  { nome: "treino-do-aluno", caminho: "/alunos/101/treino/107", acesso: "professor" },
  // Feedback escrito pelo professor (#758).
  { nome: "treino-do-aluno-com-feedback", caminho: "/alunos/101/treino/111", acesso: "professor" },
  { nome: "feedback-professor-treino", caminho: "/alunos/101/treino/107/feedback", acesso: "professor" },
  { nome: "feedback-professor-rascunho", caminho: "/alunos/101/treino/107/feedback", acesso: "professor", clicar: ["usar-rascunho"] },
  { nome: "feedback-professor-enviado-antes", caminho: "/alunos/101/treino/111/feedback", acesso: "professor" },
  // Estados do escrever feedback sem imagem até a #804 (ids da API falsa: scripts/api-falsa-feedback-professor.js). Carregando e erro: o navegador pendura ou derruba o GET.
  { nome: "feedback-professor-carregando", caminho: "/alunos/101/treino/107/feedback", acesso: "professor", simular: "feedback-carregando", soCarregar: true, esperarPor: "estado-carregando" },
  { nome: "feedback-professor-erro", caminho: "/alunos/101/treino/107/feedback", acesso: "professor", simular: "feedback-erro" },
  { nome: "feedback-professor-excedeu", caminho: "/alunos/101/treino/107/feedback", acesso: "professor", preencher: [["campo-feedback", TEXTO_720]] }, // 720/700
  { nome: "feedback-professor-rascunho-429", caminho: "/alunos/104/treino/107/feedback", acesso: "professor", clicar: ["usar-rascunho"] },
  { nome: "feedback-professor-rascunho-recusado", caminho: "/alunos/101/treino/112/feedback", acesso: "professor", clicar: ["usar-rascunho"] },
  { nome: "feedback-professor-sem-exemplos", caminho: "/alunos/102/treino/107/feedback", acesso: "professor" },
  { nome: "feedback-professor-conexao-desfeita", caminho: "/alunos/103/treino/107/feedback", acesso: "professor" },
  { nome: "feedback-professor-dialogo-sair", caminho: "/alunos/101/treino/107/feedback", acesso: "professor", preencher: [["campo-feedback", "Texto de exemplo ainda não enviado."]], clicar: ["voltar"] },
  { nome: "feedback-professor-dialogo-apagar", caminho: "/alunos/101/treino/111/feedback", acesso: "professor", clicar: ["apagar-feedback"] },
  { nome: "feedback-professor-dialogo-substituir", caminho: "/alunos/101/treino/107/feedback", acesso: "professor", preencher: [["campo-feedback", "Texto de exemplo do professor."]], clicar: ["usar-rascunho"] },
  { nome: "feedback-professor-erro-ao-enviar", caminho: "/alunos/101/treino/113/feedback", acesso: "professor", preencher: [["campo-feedback", "Texto de exemplo do professor."]], clicar: ["enviar"] }, // o PUT do treino 113 dá 500
  // Feedback de semana e quinzena (#773, spec Parte 4). Períodos da API falsa (hoje fixo em 14/12/2026): ver scripts/api-falsa-feedback-professor.js.
  // `preencherDepois` digita depois dos `clicar` (trocar de período limpa o campo); `periodo-<secao>-<periodo_inicio>` escolhe na folha.
  { nome: "ficha-feedback-periodo", caminho: "/alunos/101", acesso: "professor", rolarAoFim: true },
  { nome: "ficha-sem-treinos-feedback-periodo", caminho: "/alunos/102", acesso: "professor", rolarAoFim: true },
  { nome: "feedback-periodo-semana", caminho: "/alunos/101/feedback/semana", acesso: "professor" },
  { nome: "feedback-periodo-quinzena", caminho: "/alunos/101/feedback/quinzena", acesso: "professor" }, // a frase de 90 caracteres e a linha do plano B
  { nome: "feedback-periodo-semana-resumo", caminho: "/alunos/101/feedback/semana", acesso: "professor", alto: true }, // #896: a tela com a altura do conteúdo, para o resumo com as linhas da recuperação aparecer inteiro (a 360 e a 360 com fonte a 2x)
  { nome: "feedback-periodo-quinzena-resumo", caminho: "/alunos/101/feedback/quinzena", acesso: "professor", alto: true },
  { nome: "feedback-periodo-folha", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo"] },
  { nome: "feedback-periodo-folha-quinzena", caminho: "/alunos/101/feedback/quinzena", acesso: "professor", clicar: ["botao-periodo"] },
  { nome: "feedback-periodo-quinzena-cruza-ano", caminho: "/alunos/101/feedback/quinzena", acesso: "professor", clicar: ["botao-periodo", "periodo-enviado-2025-12-29"] }, // 31 caracteres
  { nome: "feedback-periodo-sem-treinos", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-11-23"] },
  { nome: "feedback-periodo-sem-treinos-quinzena", caminho: "/alunos/101/feedback/quinzena", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-11-16"] },
  { nome: "feedback-periodo-fora-da-janela", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-enviado-2025-11-17"] },
  { nome: "feedback-periodo-ja-enviado", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-11-30"] },
  { nome: "feedback-periodo-da-ia", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["da-ia-alternar"] },
  { nome: "feedback-periodo-contador-900", caminho: "/alunos/101/feedback/semana", acesso: "professor", preencher: [["campo-feedback", TEXTO_900]] },
  { nome: "feedback-periodo-contador-1000", caminho: "/alunos/101/feedback/semana", acesso: "professor", preencher: [["campo-feedback", TEXTO_1000]] },
  { nome: "feedback-periodo-excedeu", caminho: "/alunos/101/feedback/semana", acesso: "professor", preencher: [["campo-feedback", TEXTO_1020]] }, // 1.020/1.000
  { nome: "feedback-periodo-rascunho", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["usar-rascunho"] },
  { nome: "feedback-periodo-rascunho-429", caminho: "/alunos/104/feedback/semana", acesso: "professor", clicar: ["usar-rascunho"] },
  { nome: "feedback-periodo-rascunho-recusado", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-10-26", "usar-rascunho"] },
  { nome: "feedback-periodo-rascunho-sem-treino", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-10-05", "usar-rascunho"] },
  { nome: "feedback-periodo-sem-exemplos", caminho: "/alunos/102/feedback/semana", acesso: "professor" },
  { nome: "feedback-periodo-conexao-desfeita", caminho: "/alunos/103/feedback/semana", acesso: "professor" },
  { nome: "feedback-periodo-carregando", caminho: "/alunos/101/feedback/semana", acesso: "professor", simular: "feedback-carregando", soCarregar: true, esperarPor: "estado-carregando" },
  { nome: "feedback-periodo-erro", caminho: "/alunos/101/feedback/semana", acesso: "professor", simular: "feedback-erro" },
  { nome: "feedback-periodo-dialogo-trocar", caminho: "/alunos/101/feedback/semana", acesso: "professor", preencher: [["campo-feedback", "Texto de exemplo ainda não enviado."]], clicar: ["botao-periodo", "periodo-recente-2026-11-30"] },
  { nome: "feedback-periodo-dialogo-apagar", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-11-30", "apagar-feedback"] },
  { nome: "feedback-periodo-dialogo-substituir", caminho: "/alunos/101/feedback/semana", acesso: "professor", preencher: [["campo-feedback", "Texto de exemplo do professor."]], clicar: ["usar-rascunho"] },
  { nome: "feedback-periodo-periodo-invalido", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-10-12"], preencherDepois: [["campo-feedback", "Texto de exemplo do professor."]], clicarDepois: ["enviar"] }, // o PUT dá 422 periodo_invalido
  { nome: "feedback-periodo-erro-ao-enviar", caminho: "/alunos/101/feedback/semana", acesso: "professor", clicar: ["botao-periodo", "periodo-recente-2026-10-19"], preencherDepois: [["campo-feedback", "Texto de exemplo do professor."]], clicarDepois: ["enviar"] }, // o PUT dá 500
  // `textoUnico`: a captura acrescenta o tema e o tamanho ao texto, porque a API falsa guarda o envio e Enviar fica desligado para o mesmo texto.
  // Deve ficar depois das rotas do treino 111 do professor: o envio grava na memória da API falsa e o treino passa a mostrar "editado em 26/11".
  { nome: "treino-do-aluno-feedback-editado", caminho: "/alunos/101/treino/111/feedback", acesso: "professor", preencher: [["campo-feedback", "Texto de exemplo editado pelo professor."]], textoUnico: true, clicar: ["enviar"], esperarTexto: "editado em 26/11" },
  { nome: "caixa-v3-sem-alunos", caminho: "/caixa-do-dia", acesso: "professor2" },
  { nome: "alunos-cancelar-convite", caminho: "/alunos", acesso: "professor", clicar: ["cancelar-convite-901"] },
  { nome: "alunos-desfazer", caminho: "/alunos", acesso: "professor", clicar: ["desfazer-101"] },
  { nome: "alunos-vazio", caminho: "/alunos", acesso: "professor2" },
  { nome: "alunos-so-convites", caminho: "/alunos", acesso: "professor3" },
  { nome: "alunos-erro-rede", caminho: "/alunos", acesso: "professor4" },
  { nome: "alunos-erro", caminho: "/alunos", acesso: "professor6" },
  { nome: "sair-dialogo", caminho: "/conta", clicar: ["conta-sair"] },
  // Conexões por código (#664, spec docs/design/telas/professor-e-conexoes.md). Códigos sintéticos do cabeçalho de api-falsa.mjs.
  { nome: "conexoes", caminho: "/conexoes" }, // atleta 1: Carlos conectado e Paulo "Aguardando você"
  { nome: "conexoes-vazio", caminho: "/conexoes", acesso: "atleta2" },
  { nome: "conexoes-termo-mudou", caminho: "/conexoes", acesso: "atleta47" },
  { nome: "conexoes-dois", caminho: "/conexoes", acesso: "atleta41" },
  { nome: "conexoes-erro-rede", caminho: "/conexoes", acesso: "atleta44" },
  { nome: "conexoes-erro", caminho: "/conexoes", acesso: "atleta43" },
  { nome: "conexoes-o-que-ve", caminho: "/conexoes", clicar: ["ver-11"] },
  { nome: "conexoes-desfazer", caminho: "/conexoes", clicar: ["desfazer-11"] },
  { nome: "conexoes-desfeita", caminho: "/conexoes", clicar: ["desfazer-11", "confirmar"] },
  { nome: "conexoes-erro-ao-desfazer", caminho: "/conexoes", acesso: "atleta46", clicar: ["desfazer-11", "confirmar"] },
  { nome: "inicio-v5-professor-um", caminho: "/", acesso: "atleta7" },
  { nome: "inicio-v5-professor-dois", caminho: "/", acesso: "atleta41" },
  { nome: "inicio-v5-professor-tres", caminho: "/", acesso: "atleta42" },
  { nome: "inicio-v5-professor-convite", caminho: "/", acesso: "atleta2" },
  { nome: "conexoes-codigo", caminho: "/conexoes/codigo" },
  { nome: "conexoes-codigo-preenchido", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "K7M29QXD"]] },
  { nome: "conexoes-codigo-invalido", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "ZZZZ2222"]], clicar: ["continuar"] },
  { nome: "conexoes-codigo-muitas-tentativas", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "MUCHAS22"]], clicar: ["continuar"] },
  { nome: "conexoes-codigo-erro", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "FALHA222"]], clicar: ["continuar"] },
  { nome: "conexoes-codigo-sem-rede", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "QUEDA222"]], clicar: ["continuar"] },
  { nome: "conexoes-codigo-professor", caminho: "/conexoes/codigo", acesso: "professor" },
  { nome: "conexoes-aceitar", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "K7M29QXD"]], clicar: ["continuar"] },
  { nome: "conexoes-aceitar-marcado", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "K7M29QXD"]], clicar: ["continuar", "li-e-concordo"] },
  { nome: "conexoes-aceitar-venceu", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "VENCEU22"]], clicar: ["continuar", "li-e-concordo", "aceitar-e-conectar"] },
  { nome: "conexoes-aceitar-ja-conectado", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "JACONEC2"]], clicar: ["continuar", "li-e-concordo", "aceitar-e-conectar"] },
  { nome: "conexoes-aceitar-mudou", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "MUDA2222"]], clicar: ["continuar", "li-e-concordo", "aceitar-e-conectar"] },
  { nome: "conexoes-conectado", caminho: "/conexoes/codigo", preencher: [["campo-codigo", "K7M29QXD"]], clicar: ["continuar", "li-e-concordo", "aceitar-e-conectar"] },
];

// Acesso sintético que a captura guarda no navegador antes de abrir a rota (`null`: sem acesso).
function acessoDaRota(rota) {
  if ("acesso" in rota) return rota.acesso ? ACESSOS[rota.acesso] : null;
  return rota.caminho.startsWith("/caixa-do-dia") ? ACESSOS.professor : ACESSOS.atleta;
}

// Respostas simuladas da caixa do dia (só dado sintético). `alterar` recebe o JSON da API falsa; `abortar` derruba a conexão.
const SIMULACOES = {
  vazio: { alterar: (c) => ({ ...c, alunos: [], novos: [] }) },
  "sem-motivo": { alterar: (c) => ({ ...c, alunos: c.alunos.filter((a) => a.sem_motivo), novos: [] }) },
  rede: { abortar: true },
  // Lote: `put` troca a resposta do `PUT` (`pendurar` nunca responde: estado "salvando"); `depois` altera as leituras seguintes da caixa.
  salvando: { put: { pendurar: true } },
  "lote-erro": { put: { status: 404, corpo: { detail: [{ loc: ["body"], msg: "atividade não encontrada", type: "atividade_nao_encontrada" }] } } },
  "lote-salvo": { depois: (c) => ({ ...c, novos: [] }) },
  // Entrar (#502): `sessao` troca a resposta de `/sessao` no método dado (`abortar` derruba a conexão, `pendurar` nunca responde);
  // `senha` responde o `PUT /conta/senha` sem tocar na API falsa (que revogaria o acesso das outras capturas).
  "entrar-rede": { sessao: { metodo: "POST", abortar: true } },
  entrando: { sessao: { metodo: "POST", pendurar: true } },
  "verificar-rede": { sessao: { metodo: "GET", abortar: true } },
  "verificar-pendurado": { sessao: { metodo: "GET", pendurar: true } },
  "troca-ok": { senha: { token: "token-sintetico-atleta-1", expira_em: "2099-12-31T23:59:59Z" } },
  // Termo (#503): `termo` altera ou derruba a resposta de `GET /termo-de-consentimento` no navegador.
  "termo-definitivo": { termo: { alterar: (t) => ({ ...t, provisorio: false }) } },
  "termo-erro": { termo: { status: 500, corpo: { detail: "erro sintético" } } },
  // Escrever feedback (#804): `feedbackGet` pendura ou troca a resposta do GET da tela (os outros métodos e o preflight seguem para a API falsa).
  "feedback-carregando": { feedbackGet: { pendurar: true } },
  "feedback-erro": { feedbackGet: { status: 500, corpo: { detail: "erro sintético" } } },
  "404": { status: 404, corpo: { detail: [{ loc: ["path", "professor_id"], msg: "professor inexistente", type: "professor_inexistente" }] } },
};
const TAMANHOS = [
  { nome: "390", largura: 390, altura: 844 },
  { nome: "1280", largura: 1280, altura: 900 },
];
const TAMANHO_ALTO = { nome: "390-alto", largura: 390, altura: 844, alto: true };
// Opt-in (`--360`): o 360 da spec e o 360 com a fonte a 2x (aproximação: a captura multiplica o `font-size` e o `line-height` de cada elemento).
const TAMANHO_360 = { nome: "360", largura: 360, altura: 780 };
// Tetos da fonte do sistema que o app aplica (`maxFontSizeMultiplier`): a captura a 2x multiplica o `font-size` por no máximo isso nesses elementos, como um celular
// faria. `__tests__/tetoDeFonte.test.tsx` confere que os componentes usam os mesmos valores.
const TETOS_DE_FONTE = [
  { seletor: '[data-testid="semana-valor"]', teto: 1.3 }, // BlocoSemana: TETO_NUMERO_HEROI
  { seletor: '[data-testid^="dia-"]', teto: 1.2 }, // BlocoSemana: TETO_ROTULO_DIA
  { seletor: '[data-testid^="aba-"]', teto: 1.2 }, // BarraDeAbas: TETO_ROTULO_ABA
];
const TAMANHO_360_FONTE_2X = { nome: "360-fonte2x", largura: 360, altura: 780, fonte: 2 };
const ALTURA_MAXIMA = 3000;
const TEMAS = ["claro", "escuro"];
const PORTAS_PROIBIDAS = [8000, 5433];

const nomeArquivo = (rota, tema, tamanho) => `${rota.nome}-${tema}-${tamanho.nome}.png`;

// Todas as combinações rota x tema x tamanho, na ordem rota, tema, tamanho. `so` filtra rotas pelo nome.
// `alto` acrescenta o 390 com a altura do conteúdo (sufixo -390-alto) e `tamanhos360` o 360 e o 360 com fonte a 2x, sem mudar os tamanhos padrão.
function planoDeCapturas(so = [], alto = false, tamanhos360 = false) {
  const rotas = so.length ? ROTAS.filter((r) => so.includes(r.nome)) : ROTAS;
  const plano = [];
  const tamanhos = [...TAMANHOS, ...(alto ? [TAMANHO_ALTO] : []), ...(tamanhos360 ? [TAMANHO_360, TAMANHO_360_FONTE_2X] : [])];
  for (const rota of rotas) for (const tema of TEMAS) for (const tamanho of tamanhos) plano.push({ rota, tema, tamanho });
  return plano;
}

// Recusa porta de API proibida (8000 é a API de verdade; 5433 é o Postgres) e URL que não seja local.
function validarApiUrl(url) {
  let u;
  try {
    u = new URL(url);
  } catch {
    throw new Error(`CAPTURAS_API_URL inválida: ${url}`);
  }
  if (!["localhost", "127.0.0.1"].includes(u.hostname)) throw new Error("CAPTURAS_API_URL precisa ser local (localhost ou 127.0.0.1).");
  if (PORTAS_PROIBIDAS.includes(Number(u.port))) throw new Error(`Porta ${u.port} não é permitida: use a API falsa ou outra porta.`);
  return u.origin;
}

const ehArquivo = (p) => {
  try {
    return existsSync(p) && statSync(p).isFile();
  } catch {
    return false;
  }
};

// Arquivo do export estático para um caminho de URL: o próprio arquivo, `<caminho>.html`, `<caminho>/index.html`,
// a rota dinâmica `<pasta>/[id].html`, ou o index.html (rota desconhecida, como num host de página única).
function arquivoDaRota(raiz, caminho) {
  const limpo = normalize(decodeURIComponent(caminho.split("?")[0])).replace(/^(\.\.[/\\])+/, "");
  const base = join(raiz, limpo);
  const padrao = join(raiz, "index.html");
  if (!base.startsWith(raiz)) return padrao;
  const candidatos = [base, `${base}.html`, join(base, "index.html")];
  const partes = limpo.split(sep).filter(Boolean);
  if (partes.length >= 2) candidatos.push(join(raiz, ...partes.slice(0, -1), "[id].html"));
  return candidatos.find(ehArquivo) ?? padrao;
}

// Altura da janela para o modo alto: a do conteúdo medido (scrollHeight), no mínimo a do celular e no máximo ALTURA_MAXIMA.
function alturaAlta(medida, minima = 844) {
  const n = Number.isFinite(medida) ? Math.ceil(medida) : minima;
  return Math.min(ALTURA_MAXIMA, Math.max(minima, n));
}

// Encerramento idempotente: roda as limpezas (em ordem inversa) uma só vez, mesmo chamado várias vezes.
function criarEncerramento(limpezas) {
  let promessa = null;
  return () => {
    promessa ??= (async () => {
      for (const f of limpezas.splice(0).reverse()) {
        try {
          await f();
        } catch {}
      }
    })();
    return promessa;
  };
}

module.exports = { TETOS_DE_FONTE, ACESSOS, SENHA_SINTETICA, acessoDaRota, SIMULACOES, TAMANHO_ALTO, TAMANHO_360, TAMANHO_360_FONTE_2X, ALTURA_MAXIMA, alturaAlta, criarEncerramento, ROTAS, TAMANHOS, TEMAS, PORTAS_PROIBIDAS, nomeArquivo, planoDeCapturas, validarApiUrl, arquivoDaRota };
