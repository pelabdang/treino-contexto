"""Desfazer a conexao pelos dois lados e as listas das conexoes vivas (#661, ADR 0018, itens 3 e 8).

- `desfazer`: apaga a linha do vinculo e acrescenta o evento (`revogado` pelo atleta, `desfeito_pelo_professor` pelo professor);
  so o `consentimento_evento` guarda quem desfez. Apaga tambem as conversas do chat do professor sobre o aluno (mesma transacao).
- `alunos_do_professor`: so pelo filtro unico (`atletas_do_professor`), em ordem de nome, com o texto do ultimo treino sempre pronto.
- `linha_seu_professor`: a linha do Inicio ja montada (texto visivel e rotulo falado); o app nao monta frase.
Nada daqui escreve nome ou treino em log.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import Atividade, Atleta, ConsentimentoEvento, Conta, Conversa, Mensagem, VinculoProfessorAtleta
from app.servicos import consentimento as cons
from app.servicos.convite import com_fuso
from app.servicos.fuso import FUSO_PADRAO, data_local
from app.servicos.professor import atletas_do_professor


class ConexaoInexistente(Exception):
    """Sem vinculo (atleta) ou aluno fora do filtro (professor): o mesmo 404 de sempre."""


def _apagar_conversas_do_professor(session: Session, atleta_id: int, professor_id: int) -> None:
    """Conversas do chat do professor sobre este aluno (ADR 0018, item 3), na mesma transacao do desfazer."""
    contas = select(Conta.id).where(Conta.professor_id == professor_id)
    onde = (Conversa.atleta_id == atleta_id, Conversa.dono_papel == "professor", Conversa.dono_conta_id.in_(contas))
    session.execute(delete(Mensagem).where(Mensagem.conversa_id.in_(select(Conversa.id).where(*onde))))
    session.execute(delete(Conversa).where(*onde))


def desfazer(session: Session, atleta_id: int, professor_id: int, quem: str, agora: datetime) -> None:
    """Sem commit. `quem` e `atleta` ou `professor`.

    O atleta desfaz qualquer vinculo seu (inclusive o do operador ainda sem consentimento: sem evento, nada foi consentido).
    O professor so desfaz aluno VISIVEL a ele (consentimento ativo); senao e o mesmo 404 de aluno inexistente.
    Os dados do atleta e o que o professor ja confirmou nos treinos ficam. Reconectar e com codigo novo.
    """
    v = session.get(VinculoProfessorAtleta, (professor_id, atleta_id))
    if v is None or (quem == "professor" and not cons.ativo(v, agora)):
        raise ConexaoInexistente()
    if v.consentimento_em is not None and (quem == "professor" or v.consentimento_revogado_em is None):
        session.add(ConsentimentoEvento(
            atleta_id=atleta_id, professor_id=professor_id, termo_versao=v.termo_versao or cons.TERMO_VIGENTE, ocorrida_em=agora,
            acao="desfeito_pelo_professor" if quem == "professor" else "revogado", convite_id=v.convite_id))
    session.delete(v)
    _apagar_conversas_do_professor(session, atleta_id, professor_id)
    session.flush()


# ---------- lista do professor ----------

JANELA_ULTIMO_TREINO_DIAS = 14
DIAS_CURTOS = ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")
SEM_TREINO_TEXTO = f"Sem treino em {JANELA_ULTIMO_TREINO_DIAS} dias"  # 21 caracteres: cabe em uma linha ao lado do botao (limite 28, spec da Lia)


@dataclass(frozen=True)
class AlunoOut:
    atleta_id: int
    nome: str
    conectado_desde: datetime
    conectado_texto: str  # "Conectado desde 10/11/26"
    ultimo_treino_texto: str


def ultimo_treino_texto(session: Session, atleta_id: int, agora: datetime) -> str:
    """"Último treino: ter, 25/11" (data local do treino) ou a frase de sem treino (ultimo treino ha 14 dias ou mais, ou nenhum)."""
    achado = session.execute(
        select(Atividade.inicio, Atividade.fuso_min).where(Atividade.atleta_id == atleta_id, Atividade.inicio <= agora)
        .order_by(Atividade.inicio.desc()).limit(1)
    ).first()
    if achado is None:
        return SEM_TREINO_TEXTO
    dia = data_local(achado[0], achado[1])
    if (agora.astimezone(FUSO_PADRAO).date() - dia).days >= JANELA_ULTIMO_TREINO_DIAS:
        return SEM_TREINO_TEXTO
    return f"Último treino: {DIAS_CURTOS[dia.weekday()]}, {dia.strftime('%d/%m')}"


def alunos_do_professor(session: Session, professor_id: int, agora: datetime) -> list[AlunoOut]:
    """So as conexoes vivas (o filtro unico), em ordem de nome."""
    linhas = session.execute(
        select(Atleta.id, Atleta.nome, VinculoProfessorAtleta.consentimento_em)
        .join(VinculoProfessorAtleta, (VinculoProfessorAtleta.atleta_id == Atleta.id) & (VinculoProfessorAtleta.professor_id == professor_id))
        .where(Atleta.id.in_(atletas_do_professor(professor_id, agora))).order_by(Atleta.nome, Atleta.id)
    ).all()
    return [AlunoOut(i, nome, com_fuso(desde), cons.conectado_texto(desde), ultimo_treino_texto(session, i, agora)) for i, nome, desde in linhas]


# ---------- linha "Seu professor" do Inicio ----------

@dataclass(frozen=True)
class LinhaSeuProfessor:
    texto: str
    rotulo_falado: str
    quantidade: int
    acao: str | None  # "Digitar" quando nao ha conexao (o app desenha o ›)


def _lista_falada(nomes: list[str]) -> str:
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def linha_seu_professor(nomes_ativos: list[str]) -> LinhaSeuProfessor:
    """A linha pronta. `nomes_ativos`: so quem de fato ve os dados do atleta, ja em ordem de nome. O app nao monta frase."""
    n = len(nomes_ativos)
    if n == 0:
        # texto curto (cabe em 390 pt, #691); o rotulo falado segue com a frase completa
        return LinhaSeuProfessor("Tem um código do professor?", "Tem um código do seu professor? Digitar o código.", 0, "Digitar")
    partes = nomes_ativos[0].split()
    primeiro = partes[0] if partes else nomes_ativos[0]
    if n == 1:
        return LinhaSeuProfessor(f"{primeiro} vê seus treinos",
                                 f"{nomes_ativos[0]} vê seus treinos e check-ins. Abre suas conexões.", 1, None)
    return LinhaSeuProfessor(f"{primeiro} e mais {n - 1} veem seus treinos",
                             f"{_lista_falada(nomes_ativos)} veem seus treinos e check-ins. Abre suas conexões.", n, None)
