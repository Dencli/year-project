import sqlalchemy as sa

from alembic import op

revision = '0001_predictions'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'predictions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('animal_type', sa.String(10), nullable=False),
        sa.Column('animal', sa.JSON(), nullable=False),
        sa.Column('prediction', sa.Integer(), nullable=False),
        sa.Column('probability', sa.Float(), nullable=False),
        sa.Column('threshold', sa.Float(), nullable=False),
        sa.Column('model_version', sa.String(100), nullable=False),
        sa.Column('duration_ms', sa.Float(), nullable=False),
    )
    op.create_index('ix_predictions_animal_type', 'predictions', ['animal_type'])
    op.create_index('ix_predictions_prediction', 'predictions', ['prediction'])


def downgrade() -> None:
    op.drop_index('ix_predictions_prediction', table_name='predictions')
    op.drop_index('ix_predictions_animal_type', table_name='predictions')
    op.drop_table('predictions')
