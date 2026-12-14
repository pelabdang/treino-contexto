"""tabela checkin_sugestao_garmin: PSE e sensacao sugeridas pelo Garmin (#791, adendo 2 da ADR 0012, item 1)

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-14 12:00:00.000000

So cria a tabela (nenhuma tabela anterior muda): uma sugestao por atividade (`UNIQUE`, `ON DELETE CASCADE`), `pse` 0 a 10 e `sensacao`
1 a 5 anulaveis (`CHECK valor_presente`: ao menos um), `origem` `fit` ou `garmin_connect`, `versao` da regra de conversao e `lida_em`.
Guarda o numero ja convertido, nunca o bruto do Garmin. O `downgrade` apaga a tabela (e as sugestoes, que sao derivadas do FIT).
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0024'
down_revision: str | None = '0023'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'checkin_sugestao_garmin',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('atividade_id', sa.Integer(), nullable=False),
        sa.Column('pse', sa.SmallInteger(), nullable=True),
        sa.Column('sensacao', sa.SmallInteger(), nullable=True),
        sa.Column('origem', sa.String(length=20), nullable=False),
        sa.Column('versao', sa.String(length=20), nullable=False),
        sa.Column('lida_em', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('pse IS NULL OR pse BETWEEN 0 AND 10', name=op.f('ck_checkin_sugestao_garmin_pse')),
        sa.CheckConstraint('sensacao IS NULL OR sensacao BETWEEN 1 AND 5', name=op.f('ck_checkin_sugestao_garmin_sensacao')),
        sa.CheckConstraint("origem IN ('fit', 'garmin_connect')", name=op.f('ck_checkin_sugestao_garmin_origem')),
        sa.CheckConstraint('pse IS NOT NULL OR sensacao IS NOT NULL', name=op.f('ck_checkin_sugestao_garmin_valor_presente')),
        sa.ForeignKeyConstraint(['atividade_id'], ['atividade.id'], name=op.f('fk_checkin_sugestao_garmin_atividade_id_atividade'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_checkin_sugestao_garmin')),
        sa.UniqueConstraint('atividade_id', name=op.f('uq_checkin_sugestao_garmin_atividade_id')),
    )


def downgrade() -> None:
    op.drop_table('checkin_sugestao_garmin')
