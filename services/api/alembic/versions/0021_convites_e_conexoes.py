"""convite, tentativa_convite, vinculo.convite_id e consentimento_evento (ADR 0018, item 7)

Revision ID: 0021
Revises: 0020
Create Date: 2026-11-29 12:00:00.000000

Aditiva: duas tabelas novas e colunas anulaveis; nenhuma linha existente muda.
- `convite`: so o hash SHA-256 do codigo (unico); `usado_em` e `atleta_id` juntos ou nenhum (CHECK).
- `tentativa_convite`: so as falhas, por conta (`ON DELETE CASCADE`), para a forca bruta.
- `vinculo_professor_atleta.convite_id`: origem do vinculo (nulo nos criados pelo operador).
- `consentimento_evento`: CHECK de `acao` passa a aceitar `desfeito_pelo_professor`; `acao` sobe de 10 para 30
  caracteres (o valor novo tem 23); `convite_id` anulavel.
No SQLite as mudancas nas tabelas existentes entram por `batch_alter_table`.
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '0021'
down_revision: str | None = '0020'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'convite',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('professor_id', sa.Integer(), sa.ForeignKey('professor.id'), nullable=False),
        sa.Column('codigo_hash', sa.String(length=64), nullable=False),
        sa.Column('etiqueta', sa.String(length=40), nullable=True),
        sa.Column('criado_em', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expira_em', sa.DateTime(timezone=True), nullable=False),
        sa.Column('usado_em', sa.DateTime(timezone=True), nullable=True),
        sa.Column('atleta_id', sa.Integer(), sa.ForeignKey('atleta.id'), nullable=True),
        sa.Column('cancelado_em', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('codigo_hash', name=op.f('uq_convite_codigo_hash')),
        sa.CheckConstraint('(usado_em IS NULL) = (atleta_id IS NULL)', name=op.f('ck_convite_uso_e_atleta')),
    )
    op.create_index('ix_convite_professor_id_criado_em', 'convite', ['professor_id', 'criado_em'])
    op.create_table(
        'tentativa_convite',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('conta_id', sa.Integer(), sa.ForeignKey('conta.id', ondelete='CASCADE'), nullable=False),
        sa.Column('ocorrida_em', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_tentativa_convite_conta_id_ocorrida_em', 'tentativa_convite', ['conta_id', 'ocorrida_em'])
    with op.batch_alter_table('vinculo_professor_atleta') as batch:
        batch.add_column(sa.Column('convite_id', sa.Integer(), nullable=True))
        batch.create_foreign_key(op.f('fk_vinculo_professor_atleta_convite_id_convite'), 'convite', ['convite_id'], ['id'])
    with op.batch_alter_table('consentimento_evento') as batch:
        batch.drop_constraint(op.f('ck_consentimento_evento_acao'), type_='check')
        batch.alter_column('acao', existing_type=sa.String(length=10), type_=sa.String(length=30), existing_nullable=False)
        batch.add_column(sa.Column('convite_id', sa.Integer(), nullable=True))
        batch.create_foreign_key(op.f('fk_consentimento_evento_convite_id_convite'), 'convite', ['convite_id'], ['id'])
        batch.create_check_constraint(
            op.f('ck_consentimento_evento_acao'), "acao IN ('aceito', 'revogado', 'desfeito_pelo_professor')"
        )


def downgrade() -> None:
    # Eventos `desfeito_pelo_professor` nao cabem no CHECK antigo: saem antes (a trilha so existe com a 0021).
    op.execute("DELETE FROM consentimento_evento WHERE acao = 'desfeito_pelo_professor'")
    with op.batch_alter_table('consentimento_evento') as batch:
        batch.drop_constraint(op.f('ck_consentimento_evento_acao'), type_='check')
        batch.drop_constraint(op.f('fk_consentimento_evento_convite_id_convite'), type_='foreignkey')
        batch.drop_column('convite_id')
        batch.alter_column('acao', existing_type=sa.String(length=30), type_=sa.String(length=10), existing_nullable=False)
        batch.create_check_constraint(op.f('ck_consentimento_evento_acao'), "acao IN ('aceito', 'revogado')")
    with op.batch_alter_table('vinculo_professor_atleta') as batch:
        batch.drop_constraint(op.f('fk_vinculo_professor_atleta_convite_id_convite'), type_='foreignkey')
        batch.drop_column('convite_id')
    op.drop_index('ix_tentativa_convite_conta_id_ocorrida_em', table_name='tentativa_convite')
    op.drop_table('tentativa_convite')
    op.drop_index('ix_convite_professor_id_criado_em', table_name='convite')
    op.drop_table('convite')
