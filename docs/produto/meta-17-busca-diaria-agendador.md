---
tipo: guia
status: em-uso
dono: nina
atualizado: 2026-12-14
links: [[produto/meta-9-como-rodar]], [[produto/meta-10-como-rodar]], [[produto/roadmap]], [[decisoes/0014-recuperacao-diaria]], [[modulos/ingestao-garmin]], [[modulos/worker]], [[modulos/clima]], [[modulos/infra]], [[diario/2026-12-14]], [[glossario]]
---
# Meta 17 (paralela): agendar a busca diária do Garmin no Agendador de Tarefas

Guia para rodar `worker.busca_diaria` **uma vez por dia** no Agendador de Tarefas do Windows. É a tarefa G2 (#783), paralela da Meta 17 e fora do critério de pronto dela. O comando é da #778 (PR #782). Detalhes do código: [[modulos/ingestao-garmin]] ("Busca diária") e [[modulos/worker]].

**Piloto local.** Só a conta do próprio atleta, na máquina dele. A biblioteca do Garmin não é oficial e pode parar de funcionar quando o Garmin mudar o login.
**Repositório público:** só valores inventados aqui (`Atleta Exemplo`, `C:\caminho\treino-contexto`). **Nunca** ponha e-mail, senha, token, nome real, data de treino ou trecho do log real num arquivo do repositório, numa issue, num PR ou numa captura.

## O que a tarefa faz
Um comando só, com **um** login:
1. `worker.buscar_garmin` dos últimos 7 dias (`--dias`, padrão 7, contando hoje).
2. `worker.buscar_recuperacao` (sono, VFC e FC de repouso; faixa própria: última noite menos 2 dias, ou o buraco mais antigo). Ver [[produto/meta-10-como-rodar]] e [[decisoes/0014-recuperacao-diaria]].

Rodar duas vezes no mesmo dia não duplica nem baixa de novo.

## Antes de agendar (na ordem)
1. **Banco de pé.** A tarefa não liga o Docker. Sem banco o comando sai com **8**, antes de qualquer login. Deixe o Postgres do piloto subindo com o Windows (veja [[modulos/infra]]) ou aceite um dia sem busca.
2. **Atleta existe.** O nome em `--atleta` precisa estar no banco (importe a exportação antes, como em [[produto/meta-9-como-rodar]]).
3. **Primeiro login com MFA, à mão.** A busca diária **nunca pergunta o código de MFA**: sem terminal na frente, ela usa só o token salvo. Sem token válido, sai com **3**. Então, uma vez, num terminal, na raiz do repositório principal:
   ```
   uv run python -m worker.buscar_garmin --atleta "Atleta Exemplo"
   ```
   com `GARMIN_EMAIL` e `GARMIN_PASSWORD` no `.env` local. Digite o código quando o comando pedir (sem eco). O token fica em `dados-garmin/`, fora do git. Se o Garmin recusar o token mais tarde, apague a pasta do token e repita este passo.
4. **Rodar a busca diária à mão uma vez.** A primeira rodada da recuperação, **sem nenhuma noite no banco**, pode buscar **até 120 noites (cerca de 130 chamadas, com pausa de 1,5 s entre elas)**. Isso leva alguns minutos e pesa na conta. Faça uma vez com você olhando e só depois agende:
   ```
   uv run python -m worker.busca_diaria --atleta "Atleta Exemplo"
   ```
   Esperado: saída `0` e uma linha nova no `busca-diaria.log` (abaixo). Nos dias seguintes são poucas chamadas.
5. **Clima.** Sem `--sem-clima`, a busca de clima **envia a posição da atividade (latitude e longitude arredondadas a 2 casas) e a data ao Open-Meteo**, serviço de terceiros ([[modulos/clima]]). Para a posição não sair da máquina, acrescente `--sem-clima` nos argumentos da tarefa. A recuperação não busca clima.

## Criar a tarefa (interface do Agendador de Tarefas)
Abra "Agendador de Tarefas" > "Criar Tarefa" (não "Criar Tarefa Básica": faltam opções).
1. **Geral:** nome `Busca diaria Garmin`. Marque "Executar somente quando o usuário estiver conectado" (o token e o `.env` são do seu usuário) e "Executar com privilégios mais altos" **desmarcado**.
2. **Disparadores > Novo:** "Diariamente", horário de manhã depois do relógio sincronizar (exemplo `07:30`), repetir a cada 1 dia. Marque "Executar tarefa o mais rápido possível após uma inicialização agendada ter sido perdida" para o PC que estava desligado.
3. **Ações > Nova > Iniciar um programa:**
   - **Programa/script:** o caminho completo do `uv`, por exemplo `C:\Users\Exemplo\.local\bin\uv.exe` (ache o seu com `where uv` no terminal).
   - **Adicione argumentos:** `run python -m worker.busca_diaria --atleta "Atleta Exemplo"` (com `--sem-clima` no fim, se for o caso).
   - **Iniciar em:** a **raiz do repositório principal**, por exemplo `C:\caminho\treino-contexto`. Não use uma worktree: `dados-garmin/`, `.env` e `dados-upload/` são relativos à raiz em que o comando roda ([[modulos/ingestao-garmin]]).
4. **Condições:** desmarque "Iniciar a tarefa somente se o computador estiver ligado na energia" se for notebook, e marque "Iniciar somente se houver conexão de rede".
5. **Configurações:** "Interromper a tarefa se ela for executada por mais de" **2 horas**; "Se a tarefa já estiver em execução: **Não iniciar uma nova instância**".
6. Salve. Clique com o botão direito na tarefa > "Executar" para testar uma vez e olhe o `busca-diaria.log`.

## Códigos de saída
O Agendador mostra o código em "Último resultado da execução".

| Código | Significa | O que fazer |
| --- | --- | --- |
| 0 | Tudo certo | Nada. |
| 1 | Configuração ou argumento (atleta inexistente, sem token e sem credenciais) | Confira o nome em `--atleta`, o `.env` e o "Iniciar em". |
| 2 | Login ou sessão recusados | Apague a pasta do token e refaça o login à mão (passo 3). |
| 3 | MFA pedido e sem terminal (token ausente ou vencido) | Refaça o login à mão (passo 3). |
| 4 | Limite de requisições do Garmin (429) | Espere até o dia seguinte; não rode de novo na hora. |
| 5 | Rede ou serviço do Garmin fora do ar | Veja a conexão; a próxima rodada completa o que faltou. |
| 6 | Outro erro do Garmin, ou FIT que falhou nos treinos | A recuperação ainda roda. Rode à mão e leia a mensagem. |
| 7 | **Já há uma execução em andamento** (trava recente) | Nada foi feito, de propósito. Veja se há outra busca aberta. |
| 8 | **Banco indisponível** | Ligue o banco e rode de novo. Nada foi buscado no Garmin. |

Os códigos 1 a 5 nos treinos **não seguem para a recuperação** e não há nova tentativa (evita bloqueio da conta). O que já foi importado antes de um erro fica no banco.

## A trava de 3 horas
O comando cria `busca-diaria.lock` em `dados-garmin/`, ao lado do token, de forma exclusiva. Uma segunda execução ao mesmo tempo (a tarefa disparando enquanto você roda à mão) sai com **7**, sem tocar em nada. Se o PC caiu no meio e deixou a trava, ela **vale por 3 horas**: depois disso o comando a refaz sozinho. Antes disso, se tiver certeza de que nada está rodando, apague o `busca-diaria.lock` à mão.

## Onde ler o resultado
`dados-garmin/busca-diaria.log`, na raiz do repositório, fora do git. **Uma linha por execução**: hora UTC, `saida=<código>`, `treinos=<código>`, `recuperacao=<código>` (`-` quando não rodou) e as contagens `chave=numero` dos dois comandos. Nunca credenciais, token, datas, valores nem texto de erro. Exemplo inventado:
```
2026-12-15T10:30:12Z saida=0 treinos=0 recuperacao=0 garmin ... | recuperacao ...
```
(as chaves das contagens são as que `buscar_garmin` e `buscar_recuperacao` imprimem.) Se o log não gravar, o comando avisa no stderr e segue.

## Como foi verificado (#783, Nina, 14/12)
- **Rodado:** `uv run python -m worker.busca_diaria --help` (opções `--atleta`, `--dias`, `--sem-clima`) e os 21 testes de `services/worker/tests/test_busca_diaria.py` (cliente falso, sem rede, sem conta): `21 passed`. Eles cobrem a trava, o 7, o 8, as paradas e o registro.
- **Não rodado:** nenhuma execução contra a conta real do Garmin (nem o login com MFA, nem a primeira rodada de 120 noites); a tarefa **não foi criada** no Agendador de Tarefas (é o passo do Angelo, na máquina dele); o Open-Meteo não foi chamado. Os passos da interface do Windows seguem a descrição das opções do Agendador, sem captura de tela.
