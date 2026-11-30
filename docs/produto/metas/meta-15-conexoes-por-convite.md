---
tipo: meta
status: em-uso
dono: paulo
atualizado: 2026-11-29
links: [[produto/roadmap]], [[produto/meta-15-como-rodar]], [[produto/termo-1-texto]], [[decisoes/0018-conexoes-professor-atleta-por-convite]], [[decisoes/0016-login-e-deploy-do-piloto]], [[decisoes/0017-chat-do-atleta]], [[decisoes/0013-feedback-automatico]], [[decisoes/0004-contrato-tela-evolucao]], [[design/telas/professor-e-conexoes]], [[design/telas/inicio-v5-direcoes]], [[modulos/api]], [[modulos/banco]], [[modulos/mobile]], [[produto/metas/meta-14-chat-do-atleta]], [[diario/2026-11-29]], [[glossario]]
---
# Meta 15: conexões por convite, Início v5 com "Seu professor" e `termo@1`

> **Situação: fechada em 29/11.** Todas as issues do critério estão fechadas (#607 e #657 a #670) e o código está no `main` (PRs #656 e
> #676 a #698). A Bia conferiu o critério na #669 (PR #690): `tests/test_e2e_meta15.py` com 24 testes, **login de verdade**, só dado
> sintético, sem rede, verdes no SQLite e no Postgres, e o guia [[produto/meta-15-como-rodar]] seguido numa worktree limpa, com a **tela
> viva contra a API**. A Lia deu **design-ok na tela rodando**, com ajustes que já entraram (#697) ou estão em revisão (#695). O Theo
> confirmou o fechamento na passagem da #671. Não verificados: celular de verdade, leitor de tela real, aluno real, o passo 10 do guia
> (máquina do Angelo) e o Groq.

## Objetivo
O professor gera um código de convite no app e manda por fora. O atleta digita o código, vê quem convidou e o termo, e aceita: isso cria a
conexão e o consentimento de uma vez. Os dois veem as conexões, qualquer um desfaz, e a conexão some dos dois lados. O Início do atleta
mostra "Seu professor" ou o convite para digitar o código.

## Entrega visível
- **Atleta:** Conta → **Conexões** (lista, "Tenho um código", digitar, quem convidou e termo, aceitar, "O que ele vê" com o termo aceito e
  a versão, desfazer), no lugar da tela `/consentimento`; a linha **"Seu professor"** no Início v5, resumida com vários professores
  ("Carlos e mais 1 veem seus treinos").
- **Professor:** as **3 abas** (Caixa do dia, Alunos, Conta), a lista de **Alunos** com os convites abertos, cancelar e desfazer, e a tela
  **Convidar aluno** (gerar, código mostrado uma vez, copiar, compartilhar com "Pulso", etiqueta opcional, 48 h, `409` do limite).
- **API:** convites, consulta e aceite, desfazer pelos dois lados, as duas listas e o `termo@1` com `escopo` (`ve[]`, `nao_ve[]`), no
  adendo 20 da [[decisoes/0004-contrato-tela-evolucao]], com o cliente regerado.
- **Banco:** migração `0021` (`convite`, `tentativa_convite`, `convite_id` no vínculo e no evento), em [[modulos/banco]].
- **Texto:** [[produto/termo-1-texto]], **provisório e marcado** até a consulta de LGPD.
- **Guia:** [[produto/meta-15-como-rodar]]. O comando `vincular` do operador saiu (#670, PR #698); os guias usam o convite.

## Critério de pronto
Resultado de cada item conforme a QA da Bia na #669 (PR #690), só com dado sintético.

| Item | Onde | Resultado |
|---|---|---|
| ADR 0018 **aceita** antes da migração `0021` | #607 | **ok** (aceita em 29/11, PR #656; a `0021` entrou depois, no PR #678) |
| Código de 8 caracteres sem `0 O 1 I L`, 48 h, uso único, **só o hash no banco** | #659, #669 | **ok** (e2e e passo 5 do guia) |
| O código nunca aparece em log, caminho ou query string | #659, #660, #669 | **ok**. O e2e confere o log do processo, as URLs de todas as chamadas, o dump das tabelas e o OpenAPI; a Bia conferiu também o log do uvicorn da API viva |
| Aceite cria conexão e consentimento **na mesma transação**; dois aceites ao mesmo tempo, um ganha | #660, #669 | **ok**. Teste com threads nos dois bancos, 5 rodadas: uma linha de vínculo e um evento |
| Inexistente, vencido, usado e cancelado dão o **mesmo `404`** (`convite_invalido`) | #660, #669 | **ok**, byte a byte (corpo e cabeçalhos), no e2e e na API viva |
| 5 falhas em 15 minutos dão `429` por conta, até com o código certo; papel errado dá o `404` de sempre | #660, #669 | **ok**. O convite segue aberto, só a conta trava; a janela de 15 minutos solta a conta; a tela mostra "Você pode tentar de novo em N min" |
| Desfazer pelos **dois lados**: o professor não vê mais o atleta, nenhuma resposta o traz nem muda uma contagem; some das duas listas; só o `consentimento_evento` guarda quem desfez | #661, #669 | **ok**. Some das listas e da caixa do dia, a contagem muda, o `PUT` de tipo dá o mesmo `404`, o dado do atleta fica; desfazer duas vezes dá `404` |
| `termo@1` com o texto da Nina e o `escopo` no `GET` do termo e na consulta do código, na mesma constante; provisório e marcado; vínculos na `@0` passam a "sem consentimento" | #658, #662, #669 | **ok**. O código bate com a nota byte a byte (conferido pela Nina por script); o atleta na `@0` sai da lista e da caixa do professor e volta com código novo; aceitar com a `@0` dá `409` sem gastar o código |
| Exclusão de conta apaga convites e tentativas | #661, #669 | **ok** (`worker.excluir_conta` apaga convites usados, tentativas e eventos; o convite aberto do professor fica) |
| Telas do atleta, do professor e a linha "Seu professor" com teste por estado e **design-ok da Lia na tela rodando** | #663 a #667, #669 | **ok**. Testes por estado nos PRs #679, #681, #683 e #686. **design-ok: sim**, na Expo web contra a API real, sem bloqueio, com seis ajustes: quatro no PR #697 (429 neutro, termo aceito e versão em "O que ele vê", "Desfazer" com 48 pt, "+ Convidar" e "Conectado" sem repetir); os textos cortados da linha "Seu professor" em 390 pt vão na #691 (PR #696, spec, no `main`; PR #695, API, em revisão) |
| QA num clone limpo seguindo só o guia, com um professor e dois atletas sintéticos em sessões separadas, sem rede | #668, #669 | **ok**. Worktree própria, Postgres próprio, API e Expo em portas próprias, provedor falso, sem Groq. Quatro achados de texto no guia, corrigidos no PR #694 (#693) |
| Testes | todos | `tests/test_e2e_meta15.py`: 24 verdes (5 rodadas no SQLite, 1 no Postgres). Testes do guia: `77 passed, 1 skipped` na API e 147 em 12 suítes do app. No `main` depois do PR #697: `npm test` com 738 verdes (Rafa); `pytest` em `402836c`: 3719 verdes e 3 pulados (Paulo, no PR desta nota) |

## O que foi entregue
| Issue | Entrega | PR |
|---|---|---|
| #657 | Roteiro da Meta 15 com as respostas do Angelo de 29/11 | #655 |
| #607 | ADR 0018 aceita; a 0016 aponta para a 0018; a 0017 cita o `prompt_chat@3` | #656 |
| #663 | Spec do que faltava: linha resumida, nome do aluno opcional, compartilhar com "Pulso", estados | #676 |
| #658 | Texto do `termo@1` e do `escopo`, com a revisão do Caio no que vai à IA | #677, #688 |
| #659 | Migração `0021` e convites do professor (gerar, listar, cancelar; limites; hash) | #678 |
| #660 | Consulta e aceite do código (transação única, `404` uniforme, `429` por conta) | #682 |
| #661 | Desfazer pelos dois lados, as duas listas, exclusão da conta | #684 |
| #662 | `termo@1` no código, adendo 20 da ADR 0004 e cliente regerado | #685 |
| #664 | App do atleta: Conta, Conexões, digitar e aceitar | #679 |
| #665, #631 | App do atleta: lista, desfazer e a linha "Seu professor" no Início v5 | #686 |
| #666 | App do professor: 3 abas e a lista de Alunos | #681 |
| #667 | App do professor: Convidar aluno | #683 |
| #668 | Guia [[produto/meta-15-como-rodar]], glossário e diário | #689 |
| #669 | QA de ponta a ponta, `tests/test_e2e_meta15.py` | #690 |
| #692 | Ajustes da QA na tela (429 neutro, termo aceito, "Desfazer", "+ Convidar") | #697 |
| #693 | Achados da QA no guia (remissões, CORS, as 5 falhas do Bruno, listas puras) | #694 |
| #691 | Textos curtos da linha "Seu professor": spec da Lia no `main`; API da Duda em revisão | #696, #695 |
| #670 | `vincular` do operador removido; guias pelo convite | #698 |
| #671 | Resultado da meta e roteiro | este PR |

**Em aberto, fora do critério:** **#691** (PR #695, só texto visível curto; o rótulo falado já estava completo); **#680** (dois erros de
eslint nos testes do app) e **#687** (`tsc --noEmit` no check `testes`, Theo). Sobra não bloqueante, sem issue: "Sem treino nos últimos 14
dias" quebra em duas linhas na lista de Alunos (o texto vem pronto da API; a Lia decide se encurta, na Meta 16, junto da ficha).

## Decisões (regra de produto)
**Do Angelo (29/11), na entrada da meta:** a lista completa está no [[produto/roadmap]], seção "Meta 15", e na
[[produto/metas/meta-14-chat-do-atleta]]. As que mais pesaram: desfazer pelos dois lados e desfazer apaga a conexão; código de 48 h e uso
único; vários professores por atleta, numa linha resumida no Início; `termo@1` provisório até a consulta de LGPD; ficha do aluno e rotas
de leitura do professor na Meta 16.

**Do Angelo (29/11), no meio da meta, sobre o termo** (comentários do Theo na #658):
- os exemplos de estilo do professor vêm dos feedbacks que ele escreveu para **todos** os alunos dele;
- **sem filtro de nomes**: um aviso curto na tela do professor, na Meta 16 ("O seu texto vai à IA como exemplo; evite nomes"); ele aceita o
  risco do nome citado, como aceitou na observação do chat;
- ao desconectar, os feedbacks do professor para aquele aluno **saem** do conjunto de exemplos (o que já foi ao provedor não volta).

**Do Caio (29/11), condições do aceite do termo para a Meta 16:** o código tira dos exemplos o feedback de aluno desconectado, **com
teste**, e a tela do professor traz o aviso de nomes. Se um dos dois sair do escopo, o termo sobe de versão.

**Do Theo:** textos visíveis curtos na linha "Seu professor" nos três casos, rótulo falado completo (#691); o `vincular` do operador sai
no fim da meta (#670).

## O que não foi verificado
- **Celular de verdade** (Expo Go, iOS, Android): amarrado ao ensaio (decisão 10 da Meta 11). Telas vistas na Expo web.
- **Leitor de tela real:** rótulos e ordem nos testes; o rótulo falado da linha "Seu professor" foi conferido pela API e pelo e2e, não
  medido na tela nem com VoiceOver ou TalkBack.
- **Aluno real:** nenhum. O `termo@1` segue provisório até a consulta de LGPD.
- **Passo 10 do guia** (o Angelo migra o banco dele para a `0021` e reconecta o vínculo de teste por código): descrito, **não executado**.
  O Theo não mexeu no banco real; ele está na `0020`. Fica em "PRECISA DO ANGELO".
- **Groq e rede:** não usados de propósito. A meta não chama o provedor.
- Também não: `npm run capturas` (API falsa) na QA da Bia (a Nina rodou no guia, 16 capturas); o rodapé da tela de aceite na revisão da Lia
  (só o topo).

## O que ficou de fora
Como planejado: a ficha do aluno e as rotas de leitura do professor, a caixa do dia v3, o chat do professor, o feedback escrito pelo
professor com rascunho da IA e os resumos semanal e quinzenal (Meta 16); e-mail ou link de convite; aviso por push; aluno real e a revisão
jurídica do termo; servidor e deploy (Meta 13 pausada).

## Limitações conhecidas
Detalhes em [[modulos/api]], [[modulos/banco]] e no guia. Todas em texto genérico.
- **O professor continua lendo o aluno só pela caixa do dia** (decisão 5): a lista de Alunos mostra nome, "Conectado desde" e o último
  treino em texto, sem ficha.
- **O `carregar_professor` grava a versão vigente do termo**; para ver um vínculo na `@0` o guia volta a versão por SQL.
- **Cancelar um convite já cancelado dá `409`**, não `404` (o código já não vale para ninguém; não vaza nada a terceiros).
- **O reaceite muda a data de "Conectado desde"**: a conexão nova começa no novo aceite.
- **CORS da API só libera a 8081 por padrão**; a Expo em outra porta pede `CORS_ORIGENS` e `EXPO_PUBLIC_API_URL` (no guia, PR #694).

## Achados
Todos genéricos; nada do dado real.
- **A revisão do Caio mudou o sentido de duas frases do termo**: "nenhum envio leva o seu nome" era falsa para o texto livre, e o
  feedback da IA era descrito só como seria na Meta 16. Revisar o termo contra o código **antes** do aceite valeu a pena.
- **Decisões do Angelo no meio da meta, pelo PR**, entraram no termo no mesmo dia (exemplos de todos os alunos, aviso no lugar do filtro,
  saída dos exemplos ao desconectar).
- **Na QA, a tela cortou texto vindo da API** em 390 pt ("Seu professor"); texto pronto da API precisa de limite de tamanho na spec.
- **No guia:** remissões de passo erradas, o CORS sem passo, as 5 falhas do Bruno somando exatamente o limite e as listas puras (não
  objeto) sem aviso. Corrigidos no PR #694.

## O que se aprendeu
- **App contra a API falsa com o contrato da ADR** de novo funcionou: o Rafa começou as quatro telas antes das rotas e ligou na real no
  mesmo dia.
- **O gargalo previsto na Duda não travou**, porque a #660 e a #661 andaram juntas logo depois da #659.
- **Texto pronto da API tem de caber na tela**: na Meta 16, toda frase pronta nova (ficha, caixa v3, feedback) leva o tamanho máximo na
  spec e um teste de comprimento na API.
- **Correção vinda da QA ganhou issue curta** (#691, #692, #693), como combinado no fim da Meta 14; nenhum PR de mais de uma hora entrou
  sem issue.
- **O termo descreve o que ainda não existe ("pode")** para não pedir novo aceite quando a Meta 16 chegar. Isso cria dívida: as condições
  do Caio viram critério de pronto da Meta 17 (feedback do professor), senão o termo sobe de versão.

## PRECISA DO ANGELO
Na volta dele (o time segue em volta delas):
1. **Migrar o banco local dele para a `0021`**: hoje na `0020`. O Theo não mexeu no banco real. Passo 10 de [[produto/meta-15-como-rodar]].
2. **Reconectar o vínculo de teste por código** (também passo 10): com o `termo@1`, o vínculo antigo caiu para "sem consentimento".
3. ~~Aprovar a proposta da Meta 16.~~ **Respondida em 29/11** (PR #699): 1A, 2A, 3B, 4A e 5A; a área do professor virou as Metas 16 e
   17 ([[produto/roadmap]], seções "Meta 16" e "Meta 17").

## Resultado
**Meta 15 fechada em 29/11**, com cinco itens não verificados (celular, leitor de tela, aluno real, o passo 10 do Angelo e o Groq). Com
dado sintético, o professor gera um código, o atleta digita, vê quem convidou e o `termo@1`, aceita, e os dois passam a se ver nas
listas; qualquer um desfaz e a conexão some dos dois lados; o Início do atleta mostra "Seu professor" ou o convite. Só o hash do código
fica no banco, nada dele vai para log, os quatro códigos que não valem dão o mesmo `404`, e o `429` trava a conta depois de 5 falhas.
Versões no fechamento: `termo@1` (provisório), `prompt_chat@4`, `checagens_chat@1`; migrações até a `0021`.

Próxima: **Meta 16**, leitura do professor (ficha, rotas de leitura, caixa do dia v3 e chat do professor, com a ADR e a spec do feedback
em paralelo), e depois a **Meta 17** (feedback escrito pelo professor com rascunho da IA, semanal e quinzenal). Aprovadas pelo Angelo em
29/11 ([[produto/roadmap]], seções "Meta 16" e "Meta 17"); issues ainda não abertas.
