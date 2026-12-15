"""Require outcome time and loss currency pairs.

Revision ID: bb285475fa7a
Revises: 608ea4e909ec
"""
from alembic import op

revision = "bb285475fa7a"
down_revision = "608ea4e909ec"
branch_labels = None
depends_on = None

OUTCOME = "(actual_result IS NULL AND outcome_recorded_at IS NULL) OR ({}actual_result IN (0,1) AND outcome_recorded_at IS NOT NULL)"
LOSS = "(conditional_loss IS NULL AND currency IS NULL) OR ({}conditional_loss >= 0 AND currency IS NOT NULL)"


def set_checks(outcome_prefix, loss_prefix):
    with op.batch_alter_table("records") as table:
        table.drop_constraint("ck_record_outcome", type_="check")
        table.drop_constraint("ck_record_loss", type_="check")
        table.create_check_constraint("ck_record_outcome", OUTCOME.format(outcome_prefix))
        table.create_check_constraint("ck_record_loss", LOSS.format(loss_prefix))


def upgrade():
    set_checks("actual_result IS NOT NULL AND ", "conditional_loss IS NOT NULL AND ")


def downgrade():
    set_checks("", "")
