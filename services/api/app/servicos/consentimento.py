"""Consentimento registrado pelo atleta (issue #501, ADR 0016, item 7).

- O vinculo (professor acompanha atleta) e do operador; o consentimento e so do atleta dono.
- `TERMO_VIGENTE` e a versao do termo que vale hoje. Mudar o texto sobe a versao e pede novo aceite: o vinculo com versao diferente
  da vigente vale como sem consentimento (o filtro `atletas_do_professor` confere).
- Aceitar grava `consentimento_em` e `termo_versao` JUNTOS, limpa `consentimento_revogado_em` e acrescenta um `consentimento_evento`.
  Revogar grava `consentimento_revogado_em` e acrescenta o evento; o vinculo e os dados do atleta ficam. Repetir o mesmo pedido nao
  grava nada de novo (nem evento).
- O termo e PROVISORIO e marcado (decisao 4 do Angelo, ADR 0016): o texto definitivo vem da consulta de LGPD, antes do primeiro aluno real.
Nada aqui escreve nome, treino ou texto de atleta em log.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ConsentimentoEvento, Professor, VinculoProfessorAtleta
from app.ingestao.garmin.unidades import para_utc

TERMO_VIGENTE = "termo@2"
TERMO_PROVISORIO = True
# Texto e escopo (`ve[]`, `nao_ve[]`) da nota docs/produto/termo-2-texto.md. Mudou uma palavra: volte a nota antes; texto e listas mudam
# juntos e sobem a versao. Texto revisado com a Nina e o Caio (PR #785; ADR 0019, "Consequencias"; issue #760); vale
# ate a consulta de LGPD. Nao e aconselhamento juridico. O `termo@1` ficou para tras: os vinculos nele valem como sem consentimento.
TERMO_TEXTO = (
    "Termo de consentimento (provisório). Este texto ainda será revisado por um advogado e vale só para o piloto, antes de qualquer aluno real.\n\n"
    "Ao aceitar o código de convite, você liga a sua conta ao professor que aparece nesta tela. Aceitar é o seu consentimento. Estes são dados pessoais de saúde.\n\n"
    "O que o professor vê. Ele vê os seus treinos (lista, detalhes, séries de cada treino, esforços e clima), o seu check-in com a observação que você escrever, o feedback de cada treino, de cada semana e de cada quinzena (o que ele escreveu e o da IA, a inteligência artificial, que você gerou, marcado como \"da IA\"), a sua carga de treino em números, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias), a sua linha de base (o seu normal), a sua recuperação (sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso) e a sua semana-padrão. Ele pode confirmar ou corrigir o tipo de um treino. Ele vê o seu histórico todo, desde o começo.\n\n"
    "O que o professor não vê. Ele não vê a tela de Evolução nem as séries ao longo do tempo. Ele não vê as suas conversas com o chat. Ele não vê os dados de outros atletas, e você também não vê os dos outros. Ele não muda os seus check-ins nem envia treinos no seu nome.\n\n"
    "O feedback escrito pelo professor. O professor escreve o feedback dos seus treinos e pode editá-lo depois de enviar; você vê \"editado em\" com a data. Nada sai no nome dele sem ele revisar e enviar: o rascunho da IA é só um ponto de partida. Se a conexão acabar, o que ele escreveu para você continua visível para você até a exclusão da sua conta, mas deixa de servir de exemplo para a IA.\n\n"
    "O que vai a um serviço de inteligência artificial (IA). Alguns recursos usam um serviço de IA de terceiros, fora do Brasil (hoje, o Groq). O que já foi enviado a ele não podemos apagar de lá. O aplicativo não envia o seu nome, o seu e-mail, a sua posição nem o arquivo do treino. O que você escrever (a pergunta, a observação do check-in) vai como você escreveu, e o chat também envia as datas dos seus treinos.\n"
    "- Chat do atleta: quando você pergunta, a sua pergunta e os dados dos seus treinos que o chat consulta para responder (números, datas, clima, check-in) vão ao serviço. Isso inclui a observação do check-in, se a pergunta precisar dela. Não escreva nomes nem lugares na pergunta nem na observação.\n"
    "- Feedback da IA, quando você pede: ele só é gerado quando você toca em \"Gerar feedback da IA\" e vem marcado como \"da IA\". Nenhuma rotina do aplicativo gera esse feedback sozinha. Os feedbacks gerados antes continuam guardados e só aparecem quando você tocar.\n"
    "- O que vai no feedback da IA: um resumo do treino, sem a observação que você escreveu. O resumo tem números do treino, comparação com o seu normal, clima, carga, sensação, esforço percebido e as opções rápidas que você marcou no check-in (como dor). Quando existem, vão também o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso da noite anterior. O resumo não leva datas. Vale também para treino sem check-in: nesse caso o resumo vai sem a parte do check-in. Esse feedback não usa os textos do professor como exemplo.\n"
    "- Rascunho da IA, quando o professor pede: o professor pode pedir um rascunho de feedback de um treino seu. Nesse caso o mesmo resumo do treino, sem a observação que você escreveu e sem datas, vai ao serviço. O pedido é do professor, não seu.\n"
    "- Feedback do professor como exemplo: o texto que o professor escreve como feedback é enviado ao serviço de IA, como exemplo, para a IA preparar rascunhos no estilo dele. Ele vai como o professor escreveu, sem tirar nomes; por isso o professor é avisado na tela para não escrever nomes. Os exemplos são os 10 últimos feedbacks que ele enviou (de treino, de semana e de quinzena) para alunos conectados a ele, cada um cortado em até 500 caracteres. Junto de cada exemplo de treino vão a modalidade e o tipo daquele treino, de um aluno dele (que pode ser você), sem nome, sem identificação e sem data. O que ele escrever para você pode servir de exemplo para os outros alunos dele. Só entram textos escritos depois da sua conexão atual, e nunca os de aluno desconectado.\n"
    "- Resumos de vários treinos (semanal e quinzenal): o professor pode escrever o resumo de uma semana ou de uma quinzena sua, e você vê no aplicativo o que ele escreveu. Se quiser, o professor pode pedir à IA um rascunho dele: esse pedido é dele, não seu. Nesse caso o resumo do período vai ao serviço de IA, sem datas e sem a observação que você escreveu, junto com os textos dele de exemplo (descritos acima). Você também pode tocar em \"Gerar feedback da IA\" no resumo de uma semana ou de uma quinzena. Esse pedido é seu e só acontece quando você toca: o mesmo resumo do período vai ao serviço, sem datas, sem a observação que você escreveu e sem os textos do professor, e o texto volta marcado como \"da IA\". O professor pode ver esse texto. O resumo leva os treinos feitos, a comparação com a sua semana-padrão e com o seu normal, a carga, a forma do dia (uma estimativa de quanto você está descansado ou cansado hoje, pela carga dos últimos dias) e quantos check-ins e opções rápidas (como dor) você marcou. O resumo também leva o sono, a variabilidade da frequência cardíaca e a frequência cardíaca de repouso do período: o valor típico das suas noites (a mediana, o valor do meio) e a comparação com o seu normal, que vem das noites de antes do período. Isso só entra quando há noites com dado em número suficiente: com poucas noites, o resumo diz só quantas noites têm dado, e a comparação só aparece quando o seu normal já tem noites suficientes. O resumo não leva a data de nenhuma noite nem a noite de cada dia. Se o que vai nos resumos mudar além disso, você recebe um novo aviso e precisa aceitar de novo.\n"
    "- Chat do professor: o professor pode perguntar a um chat sobre você. A pergunta dele e os seus dados que o chat consulta vão ao serviço. Esse chat não vê a tela de Evolução, as suas conversas com o seu próprio chat nem os feedbacks (o do professor e o da IA).\n\n"
    "Desconectar. Você ou o professor podem desfazer a conexão quando quiserem. O acesso do professor acaba na hora.\n"
    "Desconectar não apaga os seus dados. O que o professor já confirmou (como o tipo do treino) continua. O que já foi enviado ao serviço de IA também continua. As conversas do chat do professor sobre você são apagadas. O feedback que ele escreveu para você deixa de servir de exemplo para os outros alunos; o que já foi enviado ao serviço de IA não volta.\n"
    "Para conectar de novo é preciso um código novo, e o professor volta a ver todo o seu histórico.\n\n"
    "Este termo é provisório. Antes de qualquer aluno real ele será revisado e substituído por um texto definitivo, e você terá de aceitar de novo."
)

# O app mostra as listas e nao decide permissao (ADR 0018, item 9, A).
TERMO_ESCOPO = {
    "ve": [
        "Seus treinos: lista, detalhes, séries de cada treino, esforços e clima",
        "Seu check-in, com a observação que você escrever",
        "O feedback de cada treino, semana e quinzena, o escrito por ele e o da IA que você gerou",
        "Sua carga de treino em números e a forma do dia",
        "Sua linha de base (o seu normal) e a sua recuperação: sono, variabilidade da frequência cardíaca e frequência cardíaca de repouso",
        "Sua semana-padrão",
        "Seu histórico todo, desde o começo",
    ],
    "nao_ve": [
        "A tela de Evolução e as séries ao longo do tempo",
        "As suas conversas com o chat",
        "Os dados de outros atletas",
        "Mudar os seus check-ins ou enviar treinos no seu nome (ele só confirma ou corrige o tipo do treino)",
    ],
}


class VinculoNaoEncontrado(Exception):
    pass


class TermoDesatualizado(Exception):
    """A versao enviada nao e a vigente."""


@dataclass(frozen=True)
class VinculoOut:
    professor_id: int
    nome: str
    consentimento: bool  # ativo agora: aceito, nao revogado e na versao vigente
    termo_versao: str | None
    consentimento_em: datetime | None
    consentimento_revogado_em: datetime | None
    termo_desatualizado: bool  # aceitou uma versao que nao e mais a vigente: precisa aceitar de novo
    conectado_texto: str | None = None  # "Conectado desde 10/11/26" (data local) so se `ativo`; senao nulo
    estado: str = "ativo"  # `ativo`, `aguardando` (vinculo do operador sem aceite), `termo_desatualizado` ou `revogado` (legado, de antes do desfazer apagar o vinculo)


def conectado_texto(desde: datetime) -> str:
    """"Conectado desde 10/11/26", na data local de Sao Paulo. Pronto: o app nao formata data."""
    from app.servicos.convite import com_fuso
    from app.servicos.fuso import FUSO_PADRAO

    return f"Conectado desde {com_fuso(desde).astimezone(FUSO_PADRAO).strftime('%d/%m/%y')}"


def estado_do_vinculo(v: VinculoProfessorAtleta, agora: datetime) -> str:
    if v.consentimento_em is None:
        return "aguardando"
    if v.consentimento_revogado_em is not None:
        return "revogado"
    return "ativo" if ativo(v, agora) else "termo_desatualizado"


def ativo(v: VinculoProfessorAtleta, agora: datetime) -> bool:
    """Mesma regra do filtro `atletas_do_professor` (que e quem decide de verdade; esta serve para o atleta ver o proprio estado)."""
    return (v.consentimento_em is not None and para_utc(v.consentimento_em) <= agora and v.consentimento_revogado_em is None
            and v.termo_versao == TERMO_VIGENTE)


def _saida(v: VinculoProfessorAtleta, nome: str, agora: datetime) -> VinculoOut:
    return VinculoOut(
        professor_id=v.professor_id, nome=nome, consentimento=ativo(v, agora), termo_versao=v.termo_versao,
        consentimento_em=v.consentimento_em, consentimento_revogado_em=v.consentimento_revogado_em,
        termo_desatualizado=(v.consentimento_em is not None and v.consentimento_revogado_em is None and v.termo_versao != TERMO_VIGENTE),
        estado=estado_do_vinculo(v, agora),
        conectado_texto=conectado_texto(v.consentimento_em) if ativo(v, agora) else None,
    )


def vinculos_do_atleta(session: Session, atleta_id: int, agora: datetime) -> list[VinculoOut]:
    linhas = session.execute(
        select(VinculoProfessorAtleta, Professor.nome).join(Professor, Professor.id == VinculoProfessorAtleta.professor_id)
        .where(VinculoProfessorAtleta.atleta_id == atleta_id).order_by(Professor.nome, Professor.id)
    ).all()
    return [_saida(v, nome, agora) for v, nome in linhas]


def _vinculo(session: Session, atleta_id: int, professor_id: int) -> tuple[VinculoProfessorAtleta, str]:
    linha = session.execute(
        select(VinculoProfessorAtleta, Professor.nome).join(Professor, Professor.id == VinculoProfessorAtleta.professor_id)
        .where(VinculoProfessorAtleta.atleta_id == atleta_id, VinculoProfessorAtleta.professor_id == professor_id)
    ).first()
    if linha is None:
        raise VinculoNaoEncontrado()
    return linha[0], linha[1]


def aceitar(session: Session, atleta_id: int, professor_id: int, termo_versao: str, agora: datetime) -> VinculoOut:
    """Nao faz commit. `VinculoNaoEncontrado` (sem vinculo criado pelo operador) ou `TermoDesatualizado`."""
    v, nome = _vinculo(session, atleta_id, professor_id)
    if termo_versao != TERMO_VIGENTE:
        raise TermoDesatualizado()
    if not ativo(v, agora):
        v.consentimento_em = agora
        v.termo_versao = TERMO_VIGENTE
        v.consentimento_revogado_em = None
        session.add(ConsentimentoEvento(atleta_id=atleta_id, professor_id=professor_id, acao="aceito", termo_versao=TERMO_VIGENTE,
                                        ocorrida_em=agora))
        session.flush()
    return _saida(v, nome, agora)
