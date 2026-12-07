"""Allow the shared retry policy's five attempts in the public ledger."""

from alembic import op

revision = "012"
down_revision = "011"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE public.execution_attempts
        DROP CONSTRAINT execution_attempts_attempt_no_check,
        ADD CONSTRAINT execution_attempts_attempt_no_check CHECK (attempt_no BETWEEN 1 AND 5)
    """)


def downgrade():
    # PostgreSQL rejects this downgrade if it would invalidate recorded attempts.
    op.execute("""
        ALTER TABLE public.execution_attempts
        DROP CONSTRAINT execution_attempts_attempt_no_check,
        ADD CONSTRAINT execution_attempts_attempt_no_check CHECK (attempt_no BETWEEN 1 AND 3)
    """)
