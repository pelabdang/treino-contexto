"""feedback do professor, feedback da IA por periodo, resumo_visto, uso_ia e feedback sem check-in (#753, ADR 0019, item 8)

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-07 12:00:00.000000

Quatro tabelas novas (`feedback_professor`, `feedback_ia_periodo`, `resumo_visto`, `uso_ia`) e, em `feedback_treino`:
- `atividade_id` (preenchida pelo check-in nas linhas antigas; NOT NULL; `ON DELETE CASCADE`; `UNIQUE`, no lugar do `UNIQUE (checkin_id)`);
- `exibido_em` anulavel (as linhas antigas ficam `NULL`);
- `checkin_id` e `checkin_atualizado_em` anulaveis, os dois juntos (`CHECK checkin_par`);
- a FK de `checkin_id` perde o `ON DELETE CASCADE`: apagar o feedback gerado a partir do check-in passa a ser do codigo. Sem acao no
  banco (nem `SET NULL`), um caminho que esqueca falha com erro de FK em vez de deixar texto de saude para tras.

O `downgrade` APAGA o que a 0022 nao sabe guardar: os feedbacks sem check-in, `exibido_em` e as quatro tabelas (inclusive os textos do
professor). No SQLite `feedback_treino` e recriada pelo `batch_alter_table`.
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0023'
down_revision: str | None = '0022'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_FK_CHECKIN = 'fk_feedback_treino_checkin_id_checkin_treino'
_FK_ATIVIDADE = 'fk_feedback_treino_atividade_id_atividade'
_MOTIVOS_PERIODO = (
    "'texto_reprovado', 'provedor_erro', 'provedor_tempo_limite', 'provedor_nao_configurado', 'limite_de_chamadas', "
    "'pedido_grande_demais'"
)


def _fk(tabela: str, coluna: str, alvo: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([coluna], [f'{alvo}.id'], name=op.f(f'fk_{tabela}_{coluna}_{alvo}'), ondelete='CASCADE')


def upgrade() -> None:
    with op.batch_alter_table('feedback_treino') as batch:
        batch.add_column(sa.Column('atividade_id', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('exibido_em', sa.DateTime(timezone=True), nullable=True))
    op.execute(
        'UPDATE feedback_treino SET atividade_id = '
        '(SELECT c.atividade_id FROM checkin_treino c WHERE c.id = feedback_treino.checkin_id)'
    )
    with op.batch_alter_table('feedback_treino') as batch:
        batch.alter_column('atividade_id', existing_type=sa.Integer(), nullable=False)
        batch.alter_column('checkin_id', existing_type=sa.Integer(), nullable=True)
        batch.alter_column('checkin_atualizado_em', existing_type=sa.DateTime(timezone=True), nullable=True)
        batch.drop_constraint(op.f('uq_feedback_treino_checkin_id'), type_='unique')
        batch.drop_constraint(op.f(_FK_CHECKIN), type_='foreignkey')
        batch.create_foreign_key(op.f(_FK_CHECKIN), 'checkin_treino', ['checkin_id'], ['id'])
        batch.create_foreign_key(op.f(_FK_ATIVIDADE), 'atividade', ['atividade_id'], ['id'], ondelete='CASCADE')
        batch.create_unique_constraint(op.f('uq_feedback_treino_atividade_id'), ['atividade_id'])
        batch.create_check_constraint(op.f('ck_feedback_treino_checkin_par'),
                                      '(checkin_id IS NULL) = (checkin_atualizado_em IS NULL)')
        batch.create_index(op.f('ix_feedback_treino_checkin_id'), ['checkin_id'])

    op.create_table(
        'feedback_professor',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('professor_id', sa.Integer(), nullable=False),
        sa.Column('atleta_id', sa.Integer(), nullable=False),
        sa.Column('escopo', sa.String(length=10), nullable=False),
        sa.Column('atividade_id', sa.Integer(), nullable=True),
        sa.Column('periodo_inicio', sa.Date(), nullable=True),
        sa.Column('texto', sa.String(), nullable=False),
        sa.Column('enviado_em', sa.DateTime(timezone=True), nullable=False),
        sa.Column('editado_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('atualizado_em', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("escopo IN ('treino', 'semana', 'quinzena')", name=op.f('ck_feedback_professor_escopo')),
        sa.CheckConstraint(
            "(escopo = 'treino' AND atividade_id IS NOT NULL AND periodo_inicio IS NULL) OR "
            "(escopo <> 'treino' AND atividade_id IS NULL AND periodo_inicio IS NOT NULL)",
            name=op.f('ck_feedback_professor_alvo'),
        ),
        sa.CheckConstraint(
            "length(texto) BETWEEN 1 AND 1000 AND (escopo <> 'treino' OR length(texto) <= 700)",
            name=op.f('ck_feedback_professor_texto_tamanho'),
        ),
        _fk('feedback_professor', 'professor_id', 'professor'),
        _fk('feedback_professor', 'atleta_id', 'atleta'),
        _fk('feedback_professor', 'atividade_id', 'atividade'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_professor')),
        sa.UniqueConstraint('professor_id', 'atleta_id', 'atividade_id', name='uq_feedback_professor_treino'),
        sa.UniqueConstraint('professor_id', 'atleta_id', 'escopo', 'periodo_inicio', name='uq_feedback_professor_periodo'),
    )
    op.create_index('ix_feedback_professor_professor_id_enviado_em', 'feedback_professor', ['professor_id', 'enviado_em'])
    op.create_index(op.f('ix_feedback_professor_atleta_id'), 'feedback_professor', ['atleta_id'])
    op.create_index(op.f('ix_feedback_professor_atividade_id'), 'feedback_professor', ['atividade_id'])

    op.create_table(
        'feedback_ia_periodo',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('atleta_id', sa.Integer(), nullable=False),
        sa.Column('escopo', sa.String(length=10), nullable=False),
        sa.Column('periodo_inicio', sa.Date(), nullable=False),
        sa.Column('estado', sa.String(length=20), nullable=False),
        sa.Column('motivo', sa.String(length=30), nullable=True),
        sa.Column('texto', sa.String(), nullable=True),
        sa.Column('versao_fatos', sa.String(length=20), nullable=False),
        sa.Column('versao_prompt', sa.String(length=40), nullable=False),
        sa.Column('versao_checagens', sa.String(length=40), nullable=False),
        sa.Column('provedor', sa.String(length=40), nullable=True),
        sa.Column('modelo', sa.String(length=80), nullable=True),
        sa.Column('tentativas', sa.Integer(), server_default='1', nullable=False),
        sa.Column('pacote_visto', sa.String(length=64), nullable=False),
        sa.Column('exibido_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('tentado_em', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("escopo IN ('semana', 'quinzena')", name=op.f('ck_feedback_ia_periodo_escopo')),
        sa.CheckConstraint("estado IN ('pronto', 'sem_feedback')", name=op.f('ck_feedback_ia_periodo_estado')),
        sa.CheckConstraint(f"motivo IS NULL OR motivo IN ({_MOTIVOS_PERIODO})", name=op.f('ck_feedback_ia_periodo_motivo')),
        sa.CheckConstraint("texto IS NULL OR length(texto) BETWEEN 1 AND 900",
                           name=op.f('ck_feedback_ia_periodo_texto_tamanho')),
        sa.CheckConstraint(
            "(estado = 'pronto' AND texto IS NOT NULL AND motivo IS NULL AND provedor IS NOT NULL AND modelo IS NOT NULL) OR "
            "(estado = 'sem_feedback' AND texto IS NULL AND motivo IS NOT NULL)",
            name=op.f('ck_feedback_ia_periodo_estado_campos'),
        ),
        _fk('feedback_ia_periodo', 'atleta_id', 'atleta'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_feedback_ia_periodo')),
        sa.UniqueConstraint('atleta_id', 'escopo', 'periodo_inicio', name='uq_feedback_ia_periodo_alvo'),
    )

    op.create_table(
        'resumo_visto',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('atleta_id', sa.Integer(), nullable=False),
        sa.Column('escopo', sa.String(length=10), nullable=False),
        sa.Column('periodo_inicio', sa.Date(), nullable=False),
        sa.Column('visto_em', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("escopo IN ('semana', 'quinzena')", name=op.f('ck_resumo_visto_escopo')),
        _fk('resumo_visto', 'atleta_id', 'atleta'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_resumo_visto')),
        sa.UniqueConstraint('atleta_id', 'escopo', 'periodo_inicio', name='uq_resumo_visto_alvo'),
    )

    op.create_table(
        'uso_ia',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('conta_id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.String(length=20), nullable=False),
        sa.Column('ocorrida_em', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("tipo IN ('rascunho', 'feedback_ia')", name=op.f('ck_uso_ia_tipo')),
        _fk('uso_ia', 'conta_id', 'conta'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_uso_ia')),
    )
    op.create_index('ix_uso_ia_conta_id_ocorrida_em', 'uso_ia', ['conta_id', 'ocorrida_em'])


def downgrade() -> None:
    op.drop_table('uso_ia')
    op.drop_table('resumo_visto')
    op.drop_table('feedback_ia_periodo')
    op.drop_table('feedback_professor')
    op.execute('DELETE FROM feedback_treino WHERE checkin_id IS NULL')
    with op.batch_alter_table('feedback_treino') as batch:
        batch.drop_index(op.f('ix_feedback_treino_checkin_id'))
        batch.drop_constraint(op.f('ck_feedback_treino_checkin_par'), type_='check')
        batch.drop_constraint(op.f('uq_feedback_treino_atividade_id'), type_='unique')
        batch.drop_constraint(op.f(_FK_ATIVIDADE), type_='foreignkey')
        batch.drop_constraint(op.f(_FK_CHECKIN), type_='foreignkey')
        batch.create_foreign_key(op.f(_FK_CHECKIN), 'checkin_treino', ['checkin_id'], ['id'], ondelete='CASCADE')
        batch.create_unique_constraint(op.f('uq_feedback_treino_checkin_id'), ['checkin_id'])
        batch.alter_column('checkin_id', existing_type=sa.Integer(), nullable=False)
        batch.alter_column('checkin_atualizado_em', existing_type=sa.DateTime(timezone=True), nullable=False)
        batch.drop_column('exibido_em')
        batch.drop_column('atividade_id')
