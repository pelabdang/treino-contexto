// Parte pura do comando `npm run capturas` (#418). O navegador em si não roda no `npm test`.
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// eslint-disable-next-line @typescript-eslint/no-require-imports
const { ACESSOS, SENHA_SINTETICA, acessoDaRota, SIMULACOES, ALTURA_MAXIMA, alturaAlta, criarEncerramento, ROTAS, TAMANHOS, TAMANHO_360, TAMANHO_360_FONTE_2X, TEMAS, arquivoDaRota, nomeArquivo, planoDeCapturas, validarApiUrl } = require("../scripts/capturas-lib.js");

describe("plano de capturas", () => {
  it("combina cada rota com os dois temas e os dois tamanhos (390 x 844 e 1280)", () => {
    expect(TEMAS).toEqual(["claro", "escuro"]);
    expect(TAMANHOS.map((t: { largura: number; altura: number }) => [t.largura, t.altura])).toEqual([
      [390, 844],
      [1280, 900],
    ]);
    expect(planoDeCapturas()).toHaveLength(ROTAS.length * 4);
  });

  it("filtra por nome de rota e gera nomes únicos", () => {
    const plano = planoDeCapturas(["treino-pronto"]);
    expect(plano).toHaveLength(4);
    const nomes = plano.map((p: any) => nomeArquivo(p.rota, p.tema, p.tamanho));
    expect(new Set(nomes).size).toBe(4);
    expect(nomes).toContain("treino-pronto-escuro-390.png");
  });

  it("não tem rota repetida e inclui a tela do treino com feedback", () => {
    const nomes = ROTAS.map((r: any) => r.nome);
    expect(new Set(nomes).size).toBe(nomes.length);
    expect(ROTAS.some((r: any) => r.caminho === "/treino/107")).toBe(true);
  });
});

describe("rotas da caixa do dia (#426)", () => {
  const caixa = ROTAS.filter((r: any) => r.nome.startsWith("caixa-do-dia"));
  it("tem a rota principal, o detalhe aberto e os estados simulados, em 390 e 1280, claro e escuro", () => {
    expect(caixa.map((r: any) => r.nome)).toEqual([
      "caixa-do-dia",
      "caixa-do-dia-detalhe",
      "caixa-do-dia-sem-alunos",
      "caixa-do-dia-sem-motivo",
      "caixa-do-dia-erro-rede",
      "caixa-do-dia-404",
      "caixa-do-dia-foco",
      "caixa-do-dia-selecao",
      "caixa-do-dia-folha",
      "caixa-do-dia-salvando",
      "caixa-do-dia-lote-erro",
      "caixa-do-dia-lote-salvo",
    ]);
    expect(caixa.every((r: any) => r.caminho === "/caixa-do-dia")).toBe(true);
    const plano = planoDeCapturas(["caixa-do-dia"], true);
    expect(plano.map((p: any) => nomeArquivo(p.rota, p.tema, p.tamanho))).toEqual([
      "caixa-do-dia-claro-390.png",
      "caixa-do-dia-claro-1280.png",
      "caixa-do-dia-claro-390-alto.png",
      "caixa-do-dia-escuro-390.png",
      "caixa-do-dia-escuro-1280.png",
      "caixa-do-dia-escuro-390-alto.png",
    ]);
  });
  it("a captura -selecao rola a lista até o fim", () => {
    expect(caixa.find((r: any) => r.nome === "caixa-do-dia-selecao").rolarAoFim).toBe(true);
  });
  it("toda simulação pedida existe", () => {
    for (const r of caixa) if (r.simular) expect(SIMULACOES[r.simular]).toBeDefined();
  });
  it("as simulações de lista só tiram dados da caixa", () => {
    const base = { alunos: [{ sem_motivo: false }, { sem_motivo: true }], novos: [1] };
    expect(SIMULACOES.vazio.alterar(base)).toEqual({ alunos: [], novos: [] });
    expect(SIMULACOES["sem-motivo"].alterar(base)).toEqual({ alunos: [{ sem_motivo: true }], novos: [] });
    expect(SIMULACOES["404"].status).toBe(404);
  });
  it("as simulações do lote: PUT pendurado, PUT recusado e leituras seguintes sem novos", () => {
    expect(SIMULACOES.salvando.put.pendurar).toBe(true);
    expect(SIMULACOES["lote-erro"].put.status).toBe(404);
    expect(SIMULACOES["lote-salvo"].depois({ alunos: [1], novos: [1, 2] })).toEqual({ alunos: [1], novos: [] });
  });
  it("toda rota que clica ou tecla tem só testIDs e teclas conhecidas", () => {
    for (const r of caixa) {
      for (const id of r.clicar ?? []) expect(id).toMatch(/^[a-z0-9-]+$/);
      for (const t of r.teclar ?? []) expect(["Tab", "Enter", "Escape"]).toContain(t);
    }
  });
});

describe("rotas de entrar, sair e trocar a senha (#502)", () => {
  const conta = ROTAS.filter((r: any) => /^(entrar|acesso|trocar-senha|aba-|sair)/.test(r.nome));
  it("cobre os estados da spec da Lia", () => {
    const nomes = conta.map((r: any) => r.nome);
    for (const n of ["entrar", "entrar-erro-401", "entrar-muitas-tentativas", "entrar-sem-rede", "entrar-expirou", "trocar-senha-primeiro-acesso", "trocar-senha-diferentes", "aba-conta", "aba-conta-professor", "sair-dialogo"]) {
      expect(nomes).toContain(n);
    }
  });
  it("sem o campo `acesso`: a caixa do dia abre como professor e as demais telas como atleta; `acesso: null` abre sem acesso", () => {
    expect(acessoDaRota({ nome: "x", caminho: "/caixa-do-dia" })).toBe(ACESSOS.professor);
    expect(acessoDaRota({ nome: "x", caminho: "/treino/1" })).toBe(ACESSOS.atleta);
    expect(acessoDaRota({ nome: "x", caminho: "/entrar", acesso: null })).toBeNull();
    expect(acessoDaRota({ nome: "x", caminho: "/", acesso: "trocar" })).toBe("token-sintetico-trocar");
  });
  it("toda simulação pedida existe e só dado sintético vai nos campos", () => {
    for (const r of conta) {
      if (r.simular) expect(SIMULACOES[r.simular]).toBeDefined();
      for (const [id, texto] of r.preencher ?? []) {
        expect(id).toMatch(/^campo-[a-z-]+$/);
        if (id === "campo-email") expect(texto).toMatch(/@exemplo\.com$/);
      }
    }
    expect(SENHA_SINTETICA).toMatch(/sintetica/);
  });
  it("a troca de senha capturada não passa pela API falsa (não revoga o acesso das outras capturas)", () => {
    expect(SIMULACOES["troca-ok"].senha.token).toBe(ACESSOS.atleta);
  });
});

describe("rotas das conexões (#664)", () => {
  const con = ROTAS.filter((r: any) => r.nome.startsWith("conexoes"));
  it("cobre digitar, os erros do código, o aceite e os avisos", () => {
    const nomes = con.map((r: any) => r.nome);
    for (const n of ["conexoes", "conexoes-vazio", "conexoes-termo-mudou", "conexoes-dois", "conexoes-o-que-ve", "conexoes-desfazer", "conexoes-desfeita", "conexoes-erro-ao-desfazer", "conexoes-codigo", "conexoes-codigo-invalido", "conexoes-codigo-muitas-tentativas", "conexoes-aceitar", "conexoes-aceitar-marcado", "conexoes-aceitar-mudou", "conexoes-conectado"]) expect(nomes).toContain(n);
  });
  it("cobre a linha 'Seu professor' do Início com um, dois, três e nenhum professor", () => {
    const nomes = ROTAS.map((r: any) => r.nome);
    for (const n of ["inicio-v5-professor-um", "inicio-v5-professor-dois", "inicio-v5-professor-tres", "inicio-v5-professor-convite"]) expect(nomes).toContain(n);
  });
  it("todo acesso e toda simulação pedidos existem", () => {
    for (const r of con) {
      expect(acessoDaRota(r)).toMatch(/^token-sintetico-/);
      if (r.simular) expect(SIMULACOES[r.simular]).toBeDefined();
    }
  });
});

describe("validarApiUrl", () => {
  it("aceita API local em outra porta", () => {
    expect(validarApiUrl("http://127.0.0.1:8791")).toBe("http://127.0.0.1:8791");
    expect(validarApiUrl("http://localhost:8010/")).toBe("http://localhost:8010");
  });
  it("recusa as portas 8000 e 5433 e hosts que não são locais", () => {
    expect(() => validarApiUrl("http://localhost:8000")).toThrow(/8000/);
    expect(() => validarApiUrl("http://127.0.0.1:5433")).toThrow(/5433/);
    expect(() => validarApiUrl("https://exemplo.com:9000")).toThrow(/local/);
    expect(() => validarApiUrl("lixo")).toThrow(/inválida/);
  });
});

describe("arquivoDaRota", () => {
  const raiz = mkdtempSync(join(tmpdir(), "capturas-teste-"));
  beforeAll(() => {
    mkdirSync(join(raiz, "treino"));
    writeFileSync(join(raiz, "index.html"), "i");
    writeFileSync(join(raiz, "treino", "[id].html"), "t");
    writeFileSync(join(raiz, "semana-padrao.html"), "s");
  });
  afterAll(() => rmSync(raiz, { recursive: true, force: true }));

  it("resolve rota dinâmica, página estática e raiz", () => {
    expect(arquivoDaRota(raiz, "/treino/107")).toBe(join(raiz, "treino", "[id].html"));
    expect(arquivoDaRota(raiz, "/semana-padrao")).toBe(join(raiz, "semana-padrao.html"));
    expect(arquivoDaRota(raiz, "/")).toBe(join(raiz, "index.html"));
  });
  it("cai no index.html em rota desconhecida e não sai da pasta", () => {
    expect(arquivoDaRota(raiz, "/nada")).toBe(join(raiz, "index.html"));
    expect(arquivoDaRota(raiz, "/../../etc/passwd")).toBe(join(raiz, "index.html"));
  });
});

describe("modo alto", () => {
  it("não muda o plano padrão e acrescenta o 390-alto por rota e tema", () => {
    expect(planoDeCapturas()).toHaveLength(ROTAS.length * 4);
    const plano = planoDeCapturas(["treino-pronto"], true);
    expect(plano).toHaveLength(6);
    const nomes = plano.map((p: any) => nomeArquivo(p.rota, p.tema, p.tamanho));
    expect(nomes).toContain("treino-pronto-claro-390-alto.png");
    expect(nomes).toContain("treino-pronto-escuro-390-alto.png");
  });
  it("limita a altura entre a do celular e o teto", () => {
    expect(alturaAlta(100)).toBe(844);
    expect(alturaAlta(1500.2)).toBe(1501);
    expect(alturaAlta(99999)).toBe(ALTURA_MAXIMA);
    expect(alturaAlta(NaN)).toBe(844);
  });
});

describe("criarEncerramento", () => {
  it("roda as limpezas uma só vez, em ordem inversa, mesmo chamado duas vezes", async () => {
    const ordem: string[] = [];
    const limpezas = [() => ordem.push("a"), async () => void ordem.push("b")];
    const encerrar = criarEncerramento(limpezas);
    await Promise.all([encerrar(), encerrar()]);
    await encerrar();
    expect(ordem).toEqual(["b", "a"]);
  });
  it("segue em frente se uma limpeza falhar", async () => {
    const ordem: string[] = [];
    await criarEncerramento([() => ordem.push("a"), () => { throw new Error("x"); }])();
    expect(ordem).toEqual(["a"]);
  });
});

describe("rotas de convidar aluno (#667)", () => {
  const conv = ROTAS.filter((r: any) => r.nome.startsWith("convidar"));
  it("cobre o formulário, o código, copiado e cada erro", () => {
    const nomes = conv.map((r: any) => r.nome);
    for (const n of ["convidar", "convidar-codigo", "convidar-codigo-copiado", "convidar-limite-abertos", "convidar-limite-por-hora", "convidar-erro", "convidar-resposta-perdida", "convidar-sem-rede"]) expect(nomes).toContain(n);
  });
  it("todo acesso pedido existe e é de professor", () => {
    for (const r of conv) expect(acessoDaRota(r)).toMatch(/^token-sintetico-professor-/);
  });
});

describe("rotas dos alunos do professor (#666)", () => {
  const alunos = ROTAS.filter((r: any) => r.nome.startsWith("alunos"));
  it("cobre a lista, os diálogos, o vazio, só convites e os erros", () => {
    const nomes = alunos.map((r: any) => r.nome);
    for (const n of ["alunos", "alunos-cancelar-convite", "alunos-desfazer", "alunos-vazio", "alunos-so-convites", "alunos-erro-rede", "alunos-erro"]) expect(nomes).toContain(n);
  });
  it("todo acesso pedido existe e é de professor", () => {
    for (const r of alunos) expect(acessoDaRota(r)).toMatch(/^token-sintetico-professor-/);
  });
});

describe("rotas da ficha do aluno (#708)", () => {
  const nomes = ROTAS.map((r: any) => r.nome);
  it("cobre resumo, treinos, semana, menu, desfazer, sem treinos, conexão desfeita, erro, treino do aluno e a caixa sem alunos", () => {
    for (const n of ["ficha", "ficha-treinos", "ficha-semana", "ficha-menu", "ficha-desfazer", "ficha-sem-treinos", "ficha-conexao-desfeita", "ficha-erro", "treino-do-aluno", "caixa-v3-sem-alunos"]) expect(nomes).toContain(n);
  });
  it("todo acesso pedido existe e é de professor", () => {
    for (const r of ROTAS.filter((x: any) => x.nome.startsWith("ficha") || x.nome === "treino-do-aluno")) expect(acessoDaRota(r)).toMatch(/^token-sintetico-professor-/);
  });
});

describe("rotas do chat do professor (#709)", () => {
  const nomes = ROTAS.map((r: any) => r.nome);
  it("cobre começo, resposta, conversas e conexão desfeita", () => {
    for (const n of ["chat-professor", "chat-professor-resposta", "chat-professor-conversas", "chat-professor-desfeita"]) expect(nomes).toContain(n);
  });
  it("todo acesso pedido existe e é de professor", () => {
    for (const r of ROTAS.filter((x: any) => x.nome.startsWith("chat-professor"))) expect(acessoDaRota(r)).toMatch(/^token-sintetico-professor-/);
  });
});

describe("rotas do check-in sem prazo (#727)", () => {
  const nomes = ROTAS.map((r: any) => r.nome);
  it("cobre a linha da aba Treinos, a lista com 'Mostrar mais', a lista vazia, o treino antigo e a pergunta com a linha de apoio", () => {
    for (const n of ["sem-prazo-aba-treinos", "sem-prazo-lista", "sem-prazo-lista-mais", "sem-prazo-lista-vazia", "sem-prazo-treino-antigo", "sem-prazo-pergunta1"]) expect(nomes).toContain(n);
  });
});

describe("rotas do escrever feedback do professor (#804)", () => {
  const fb = ROTAS.filter((r: any) => r.nome.startsWith("feedback-professor") || r.nome === "treino-do-aluno-feedback-editado");
  const nomes = fb.map((r: any) => r.nome);
  it("cobre os estados que faltavam", () => {
    for (const n of ["carregando", "erro", "excedeu", "rascunho-429", "rascunho-recusado", "sem-exemplos", "conexao-desfeita", "dialogo-sair", "dialogo-apagar", "dialogo-substituir", "erro-ao-enviar"]) {
      expect(nomes).toContain(`feedback-professor-${n}`);
    }
    expect(nomes).toContain("treino-do-aluno-feedback-editado");
  });
  it("usa os alunos e treinos da API falsa e só dado sintético", () => {
    const por = (n: string) => fb.find((r: any) => r.nome === n);
    expect(por("feedback-professor-sem-exemplos").caminho).toMatch(/^\/alunos\/102\//);
    expect(por("feedback-professor-conexao-desfeita").caminho).toMatch(/^\/alunos\/103\//);
    expect(por("feedback-professor-rascunho-429").caminho).toMatch(/^\/alunos\/104\//);
    expect(por("feedback-professor-rascunho-recusado").caminho).toContain("/treino/112/");
    expect(por("feedback-professor-erro-ao-enviar").caminho).toContain("/treino/113/");
    expect(por("feedback-professor-excedeu").preencher[0][1]).toHaveLength(720);
    for (const r of fb) {
      expect(r.acesso).toBe("professor");
      if (r.simular) expect(SIMULACOES[r.simular]).toBeDefined();
    }
  });
  it("o carregando espera o esqueleto aparecer e o envio de \"editado\" muda o texto a cada captura", () => {
    expect(fb.find((r: any) => r.nome === "feedback-professor-carregando").esperarPor).toBe("estado-carregando");
    expect(fb.find((r: any) => r.nome === "treino-do-aluno-feedback-editado").textoUnico).toBe(true);
    expect(fb.find((r: any) => r.nome === "treino-do-aluno-feedback-editado").esperarTexto).toBe("editado em 26/11");
  });
  it("o carregando não espera a rede ociosa e a rota que grava vem depois das que leem o treino 111", () => {
    expect(fb.find((r: any) => r.nome === "feedback-professor-carregando").soCarregar).toBe(true);
    const i = nomes.indexOf("treino-do-aluno-feedback-editado");
    for (const n of ["feedback-professor-enviado-antes", "feedback-professor-dialogo-apagar"]) expect(nomes.indexOf(n)).toBeLessThan(i);
  });
});

describe("rotas do feedback de semana e quinzena do professor (#773)", () => {
  const fp = ROTAS.filter((r: any) => r.nome.startsWith("feedback-periodo") || r.nome.endsWith("feedback-periodo"));
  const nomes = fp.map((r: any) => r.nome);
  it("cobre os estados da spec (Parte 4): folha, quinzena que cruza o ano, sem treinos, fora da janela, Da IA, contador e erros", () => {
    for (const n of ["semana", "quinzena", "folha", "folha-quinzena", "quinzena-cruza-ano", "sem-treinos", "sem-treinos-quinzena", "fora-da-janela", "ja-enviado", "da-ia", "contador-900", "contador-1000", "excedeu", "rascunho", "rascunho-429", "rascunho-recusado", "rascunho-sem-treino", "sem-exemplos", "conexao-desfeita", "carregando", "erro", "dialogo-trocar", "dialogo-apagar", "dialogo-substituir", "periodo-invalido", "erro-ao-enviar"]) {
      expect(nomes).toContain(`feedback-periodo-${n}`);
    }
    expect(nomes).toContain("ficha-feedback-periodo");
  });
  it("a tela do resumo (com as linhas da recuperação, #896) tem rota própria de semana e quinzena, do professor", () => {
    for (const n of ["semana", "quinzena"]) {
      const r = fp.find((x: any) => x.nome === `feedback-periodo-${n}-resumo`);
      expect(r).toMatchObject({ caminho: `/alunos/101/feedback/${n}`, acesso: "professor", alto: true });
    }
  });
  it("só dado sintético, do professor, com a contagem certa nos contadores", () => {
    const por = (n: string) => fp.find((r: any) => r.nome === n);
    expect(por("feedback-periodo-contador-900").preencher[0][1]).toHaveLength(900);
    expect(por("feedback-periodo-contador-1000").preencher[0][1]).toHaveLength(1000);
    expect(por("feedback-periodo-excedeu").preencher[0][1]).toHaveLength(1020);
    expect(por("feedback-periodo-quinzena-cruza-ano").clicar).toContain("periodo-enviado-2025-12-29");
    expect(por("feedback-periodo-rascunho-429").caminho).toMatch(/^\/alunos\/104\//);
    for (const r of fp) {
      expect(r.acesso).toBe("professor");
      expect(r.caminho).toMatch(/^\/alunos\/10[1-4](\/feedback\/(semana|quinzena))?$/);
      if (r.simular) expect(SIMULACOES[r.simular]).toBeDefined();
    }
  });
});

describe("tamanhos 360 e fonte a 2x (opt-in, #773)", () => {
  it("só entram com a opção; os tamanhos padrão não mudam", () => {
    expect(planoDeCapturas(["treino-pronto"])).toHaveLength(4);
    const plano = planoDeCapturas(["treino-pronto"], false, true);
    expect(plano).toHaveLength(8);
    expect(plano.map((p: any) => nomeArquivo(p.rota, p.tema, p.tamanho))).toEqual(
      expect.arrayContaining(["treino-pronto-claro-360.png", "treino-pronto-escuro-360-fonte2x.png"]),
    );
    expect([TAMANHO_360.largura, TAMANHO_360_FONTE_2X.largura, TAMANHO_360_FONTE_2X.fonte]).toEqual([360, 360, 2]);
  });
});
