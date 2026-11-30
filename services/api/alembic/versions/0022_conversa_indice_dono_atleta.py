"""indice (dono_conta_id, atleta_id) em conversa, para o chat do professor (#705, ADR 0017, adendo 1, A3)

Revision ID: 0022
Revises: 0021
Create Date: 2026-11-30 12:00:00.000000

Aditiva e minima: so um indice. Sem coluna nova: no chat do professor `dono_papel = 'professor'`, `dono_conta_id` e a conta
do professor da sessao e `atleta_id` e o aluno. Nenhuma linha existente muda.
"""
from collections.abc import Sequence

from alembic import op


revision: str = '0022'
down_revision: str | None = '0021'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index('ix_conversa_dono_conta_id_atleta_id', 'conversa', ['dono_conta_id', 'atleta_id'])


def downgrade() -> None:
    op.drop_index('ix_conversa_dono_conta_id_atleta_id', table_name='conversa')
