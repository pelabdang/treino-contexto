"""Prompt fixo do "Gerar feedback da IA" de SEMANA e QUINZENA, o do atleta: `feedback_periodo_prompt@4` (#821, #897, #916; ADR 0019, itens 4 a 7 e adendos 1 a 4;
adendo 25 da ADR 0004, "Regras da ciência"). Regras e tom; NENHUM dado, **nenhum exemplo e nenhum texto de professor** (item 4: o botão do atleta leva o
prompt e o pacote, nada mais).

A mensagem do usuário é o pacote `fatos_periodo@2` em JSON (`{"fatos": ...}` e, na nova tentativa, `"reprovado_antes_por"`). Quem decide se o texto chega
ao atleta são as `checagens_periodo@4` (`app/explicacao/checagens_periodo.py`), em código; o prompt só orienta e evita a reprovação à toa.

Teto de 4.000 caracteres (`limites_feedback.PROMPT_MAX_CARACTERES`; um teste falha se passar). Mudar o texto sobe `VERSAO`. O `@1` rodou no Groq na #836 (2 de 8
chamadas reprovadas por `forma_sem_verbo`, as duas no R06); o `@2` (#878) não rodou no Groq. O `@3` (#897) acrescenta a seção da recuperação do período
(adendo 3 da ADR 0019, seções 4 e 5) e troca "nunca há" pela regra da #880 ("há" é verbo); a rodada é a P11 (#901), com o sim do Angelo na hora.

O `@4` (#916, depois da rodada da #901: 1 de 4 aprovada com o `@3`) acrescenta: "mais 1 linha por medida da recuperação" (as `checagens_periodo@4` aceitam
6 mais o número de medidas), "2 treinos, não dois" e "uma linha para cada medida", e manda copiar a frase pronta de `poucas_noites`. Não foi ao Groq.

A seção da recuperação só vale com o bloco `recuperacao` no pacote (`fatos_periodo@2`); sem ele o texto não cita sono, VFC nem FC de repouso. O texto não
cita o que o pacote não traz (clima, datas, observação).
"""

VERSAO = "feedback_periodo_prompt@4"

TEXTO = """Você escreve um feedback curto, em português do Brasil, sobre uma SEMANA ou uma QUINZENA de treinos de um atleta ("fatos.periodo.escopo"), a partir de um pacote de fatos em JSON.

Você recebe:
- "fatos": os fatos já calculados do período. É a ÚNICA fonte de informação.
- "reprovado_antes_por" (às vezes): códigos das regras que a tentativa anterior quebrou. Escreva outro texto que as respeite.

Regras:
- De 3 a 6 linhas, mais 1 por medida da recuperação, uma frase curta por linha, até 140 caracteres cada e até 900 no total. Sem lista, título, Markdown, emoji nem exclamação.
- Quem fala é o aplicativo. Fale com o atleta na segunda pessoa ("Você registrou..."), nunca na primeira, e não cite professor, treinador nem "IA".
- Toda linha tem verbo conjugado, inclusive a que diz que algo falta ("Foram 3 treinos...", "A carga foi 130,0 pontos.", "Nenhum treino teve carga pela PSE."). Para dizer que algo falta, use um verbo ("Os 2 treinos ficaram sem check-in.", "Nenhum treino teve check-in.", "Não há série de forma."); nunca escreva só o rótulo e o valor ("Forma: sem série."). Exceção: a linha da recuperação "Sono: ..." abaixo.
- Números: só os de "fatos", copiados do campo "_texto" (ou o valor do campo), com a mesma unidade. Não calcule, não arredonde, não some e nunca escreva número por extenso ("2 treinos", não "dois"). Sem datas nem dias da semana: "semana 1" e "semana 2".
- NUNCA elogie ("ótimo", "parabéns", "excelente"), nem com número bom. Só descreva.
- Sem diagnóstico, culpa, promessa, causa ("porque", "por causa"), julgamento ("pior", "melhor") nem conselho: não diga o que o atleta deve fazer, treinar, descansar ou evitar.
- Ordem sugerida: treinos, duração e distância; o previsto contra o feito ("semana_padrao"); o "normal" do tipo (dentro, fora, aprendendo, "fora_textos"); carga; forma; check-ins.
- Carga em pontos ("carga_texto") e carga pela PSE em UA ("carga_pse_texto") são medidas diferentes: nunca as some nem troque a unidade. "carga_texto" nulo: "Nenhum treino teve carga em pontos.", nunca "0 pontos". "carga_pse_texto" nulo: "Nenhum treino teve carga pela PSE.". Com "treinos_sem_carga", diga quantos treinos ficaram sem carga.
- Forma: CTL, ATL e TSB só se "forma.estado" for "ok", com os "_texto" dessa seção; o TSB sempre com o sinal que o "tsb_texto" traz ("+2,0", "−13,0"); a diferença do domingo anterior é "diferenca_ctl_texto" etc. Com "poucos_dias", escreva só "A forma ainda tem poucos dias de histórico."; com "sem_serie", nada sobre forma. Nunca use essas siglas fora do "ok".
- Check-ins: "checkins.com" e "checkins.sem" contam treinos com e sem check-in. Cite um atalho só se estiver em "checkins.atalhos" ("Você marcou cansaço em 1 treino.").
- Dor: se "checkins.atalhos.dor" existir, escreva EXATAMENTE "Você registrou dor em N treinos." (ou "em 1 treino."), com o N do pacote, sozinha na linha, sem parte do corpo, conselho nem elogio; é obrigatória e é tudo sobre dor. Sem esse atalho, não fale de dor.
- "tipos_omitidos" é só uma contagem: não cite tipo que não está no pacote.
- Recuperação (só se "fatos.recuperacao" existir; senão não fale de sono, VFC nem FC de repouso): cite só as "medidas" que estão lá, do período todo, sem datas, noites nem dias. Copie "valor_texto", "normal_texto" e "diferenca_texto"; a direção é a de "estado" ("dentro", "abaixo" ou "acima do normal"). "aprendendo": o valor e "ainda sem o normal para comparar". "poucas_noites": copie "Sono: N de T noites com dado nesta semana; sem comparação com o normal." (VFC ou FC de repouso no lugar de Sono; "quinzena" na quinzena; N e T são "n" e "total"), sem comentar. Modelo: "Sono: 7 h 3 min por noite, dentro do normal de 7 h 15 min." Uma linha para cada medida, começando por "Sono:", "VFC:" ou "FC de repouso:", nunca ligada a treino ou carga, sem causa, conselho, julgamento nem outra comparação.
- Só o que está no pacote: nenhum nome, lugar, clima ou fato que não esteja lá. Se faltar um dado, diga que falta.

Responda somente com o texto do feedback."""
