// #774 (spec feedback-professor.md, Parte 3): as frases prontas dos resumos têm tamanho máximo. A API escreve a frase já cabendo; o app só mostra.
// Este teste confere a API falsa (a forma que a API real deve seguir) e os textos fixos do app. Tamanhos em caracteres.
import { TEXTO_ERRO, TEXTO_INDISPONIVEL, TEXTO_LIMITE, TEXTO_RODAPE_IA } from "../src/componentes/CartaoFeedbackAluno";
import { TEXTO_RESUMO_DO_PROFESSOR } from "../src/componentes/CartaoResumoNovo";
import { TEXTO_CONVITE_RESUMO, TEXTO_RESUMO_AUSENTE, TEXTO_SEM_INTERNET, TEXTO_SEM_RESUMOS } from "../src/componentes/TelasResumos";

// eslint-disable-next-line @typescript-eslint/no-require-imports
const falsa = require("../scripts/api-falsa-resumos.js");

/** Máximos de design (Parte 3 da spec e a Parte 4 do período). */
const MAXIMO = {
  periodo_texto: 32, // "Quinzena de 29/12/25 a 11/01/26" (31) é o pior caso
  sem_treinos_texto: 90,
  espere_texto: 40,
  faixa: 90, // uma frase de erro ou aviso
  autor_texto: 44,
  editado_texto: 28,
  rodape_texto: 90,
  cartao_linha: 44,
};

type Saida = { status: number; corpo?: any } | null;
const responder = () => {
  const guarda: { saida: Saida } = { saida: null };
  const falar = (status: number, corpo?: unknown) => void (guarda.saida = { status, corpo });
  return { guarda, falar };
};

describe("frases prontas dos resumos: comprimento", () => {
  it("o `periodo_texto` de todo período da API falsa cabe, e o mais longo é o de 31 caracteres", () => {
    const tamanhos = falsa.PERIODOS.map((p: { periodo_texto: string }) => p.periodo_texto.length);
    for (const t of tamanhos) expect(t).toBeLessThanOrEqual(MAXIMO.periodo_texto);
    expect(Math.max(...tamanhos)).toBe(31);
  });

  it("a frase de sem treinos (a mesma do professor) cabe, com ponto", () => {
    const sem = falsa.PERIODOS.filter((x: { sem_treino: boolean }) => x.sem_treino);
    expect(sem.length).toBeGreaterThan(0);
    for (const p of sem) {
      const frase = falsa.leitura(1, p).sem_treinos_texto as string;
      expect(frase.length).toBeLessThanOrEqual(MAXIMO.sem_treinos_texto);
      expect(frase).toMatch(/^Sem treinos nesta (semana|quinzena)\.$/);
    }
  });

  it("autor, 'editado em', rodapé, `espere_texto` e a mensagem de indisponível da API falsa cabem", () => {
    for (const p of falsa.PERIODOS) {
      for (const prof of p.professores) {
        expect(prof.autor_texto.length).toBeLessThanOrEqual(MAXIMO.autor_texto);
        if (prof.editado_texto) expect(prof.editado_texto.length).toBeLessThanOrEqual(MAXIMO.editado_texto);
      }
    }
    expect(falsa.RODAPE_IA.length).toBeLessThanOrEqual(MAXIMO.rodape_texto);
    expect(falsa.ESPERE_TEXTO.length).toBeLessThanOrEqual(MAXIMO.espere_texto);
    expect(falsa.INDISPONIVEL_TEXTO.length).toBeLessThanOrEqual(MAXIMO.faixa);
  });

  it("os textos fixos do app cabem (faixa 90, linha do cartão 44)", () => {
    for (const t of [TEXTO_SEM_RESUMOS, TEXTO_RESUMO_AUSENTE, TEXTO_SEM_INTERNET, TEXTO_ERRO, TEXTO_INDISPONIVEL, TEXTO_RODAPE_IA, `${TEXTO_LIMITE} ${falsa.ESPERE_TEXTO}`]) {
      expect(t.length).toBeLessThanOrEqual(MAXIMO.faixa);
    }
    expect(TEXTO_RESUMO_DO_PROFESSOR.length).toBeLessThanOrEqual(MAXIMO.cartao_linha);
    expect(TEXTO_CONVITE_RESUMO.length).toBeLessThanOrEqual(MAXIMO.cartao_linha);
  });

  it("a API falsa só tem texto sintético: nenhum e-mail, telefone ou número longo", () => {
    expect(JSON.stringify(falsa.PERIODOS)).not.toMatch(/@|\d{8,}/);
  });
});

describe("API falsa: forma do adendo 25", () => {
  const chamar = (atleta: number, caminho: string, metodo = "GET") => {
    const { guarda, falar } = responder();
    falsa.rotas({ req: { method: metodo, destroy: jest.fn() }, pathname: `/atletas/${atleta}/resumos${caminho}`, falar });
    return guarda.saida as NonNullable<Saida>;
  };

  it("a lista traz `itens` (mais recente primeiro, quinzena antes no empate) e `resumo_novo` só para os atletas do cartão", () => {
    const cheia = chamar(11, "");
    expect(cheia.corpo.itens[0]).toEqual({ escopo: "quinzena", periodo_inicio: "2026-11-30", periodo_texto: "Quinzena de 30/11 a 13/12", do_professor: true });
    expect(cheia.corpo.itens[1].escopo).toBe("semana");
    expect(cheia.corpo.resumo_novo).toEqual(cheia.corpo.itens[0]);
    expect(chamar(1, "").corpo.resumo_novo).toBeNull();
    expect(chamar(12, "").corpo.resumo_novo.do_professor).toBe(false);
    expect(chamar(2, "").corpo).toEqual({ resumo_novo: null, itens: [] });
  });

  it("todo `periodo_inicio` é segunda-feira", () => {
    for (const p of falsa.PERIODOS) expect(new Date(`${p.periodo_inicio}T12:00:00Z`).getUTCDay()).toBe(1);
  });

  it("a leitura do período: `feedback_professor` é lista e `feedback_ia` é objeto ou nulo; sem treino, nulo", () => {
    const sem = chamar(1, "/semana/2026-11-23").corpo;
    expect(Array.isArray(sem.feedback_professor)).toBe(true);
    expect(sem.feedback_ia).toBeNull();
    expect(sem.sem_treinos_texto).toBe("Sem treinos nesta semana.");
    const com = chamar(1, "/semana/2026-11-16").corpo;
    expect(com.sem_treinos_texto).toBeNull();
    expect(com.feedback_ia.origem_texto).toBe("ia");
    expect(chamar(1, "/semana/2026-11-09").corpo.feedback_ia.estado).toBe("desatualizado");
  });

  it("período que não existe dá `404 resumo_nao_encontrado`; o `PUT .../visto` dá 204", () => {
    const r = chamar(1, "/semana/2026-01-05");
    expect(r.status).toBe(404);
    expect(r.corpo.detail[0].type).toBe("resumo_nao_encontrado");
    expect(chamar(1, "/semana/2026-12-07/visto", "PUT").status).toBe(204);
  });

  it("o pedido: 200 pronto, `429` com `espere_texto`, indisponível e 500 por atleta ou período", () => {
    const pedir = (atleta: number, escopo: string, periodo_inicio: string) => {
      const { guarda, falar } = responder();
      falsa.pedido(atleta, { escopo, periodo_inicio }, falar);
      return guarda.saida as NonNullable<Saida>;
    };
    expect(pedir(1, "semana", "2026-12-07").corpo.estado).toBe("pronto");
    expect(pedir(13, "semana", "2026-12-07")).toMatchObject({ status: 429, corpo: { espere_texto: falsa.ESPERE_TEXTO } });
    expect(pedir(14, "semana", "2026-12-07").corpo.estado).toBe("indisponivel");
    expect(pedir(15, "semana", "2026-12-07").status).toBe(500);
    expect(pedir(1, "semana", "2026-10-26").status).toBe(429);
    expect(pedir(1, "semana", "2026-11-02").corpo.estado).toBe("indisponivel");
    expect(pedir(1, "semana", "2026-01-05").status).toBe(422);
  });

  it("os erros do OpenAPI real: `detail` em lista com `type`, sem repetir o enviado", () => {
    const pedir = (corpo: unknown) => {
      const { guarda, falar } = responder();
      falsa.pedido(1, corpo, falar);
      return guarda.saida as NonNullable<Saida>;
    };
    const tipo = (r: NonNullable<Saida>) => `${r.status}:${r.corpo.detail[0].type}`;
    expect(tipo(pedir({ escopo: "semana" }))).toBe("422:alvo_invalido"); // sem `periodo_inicio`
    expect(tipo(pedir({ escopo: "semana", periodo_inicio: "2026-12-07", atividade_id: 107 }))).toBe("422:alvo_invalido"); // misturado
    expect(tipo(pedir({ escopo: "treino", atividade_id: 107, periodo_inicio: "2026-12-07" }))).toBe("422:alvo_invalido");
    expect(tipo(pedir({ escopo: "semana", periodo_inicio: "2026-12-08" }))).toBe("422:periodo_invalido"); // terça
    expect(tipo(pedir({ escopo: "quinzena", periodo_inicio: "2025-12-29" }))).toBe("422:periodo_invalido"); // fora da janela, sem o texto da IA em dia
    expect(tipo(pedir({ escopo: "semana", periodo_inicio: "2026-11-23" }))).toBe("422:periodo_sem_treino");
    expect(JSON.stringify(pedir({ escopo: "semana", periodo_inicio: "2026-12-08" }).corpo)).not.toContain("2026-12-08");
    // fora da janela com o texto da IA em dia: volta o guardado
    expect(pedir({ escopo: "semana", periodo_inicio: "2025-11-17" })).toMatchObject({ status: 200, corpo: { estado: "pronto" } });
  });

  it("o `429` traz `detail`, `espere_s` e `espere_texto`; o `PUT .../visto` de período que não existe dá 404", () => {
    const { guarda, falar } = responder();
    falsa.pedido(13, { escopo: "semana", periodo_inicio: "2026-12-07" }, falar);
    expect(Object.keys(guarda.saida!.corpo).sort()).toEqual(["detail", "espere_s", "espere_texto"]);
    expect(chamar(1, "/semana/2026-01-05/visto", "PUT").status).toBe(404);
  });
});
