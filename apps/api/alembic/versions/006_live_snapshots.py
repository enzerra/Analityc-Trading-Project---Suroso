"""Share expiring public Coinbase results across serverless instances."""

from alembic import op

revision = "006"
down_revision = "005"


def upgrade():
    op.execute("""
        CREATE TABLE live_snapshots (
            id uuid PRIMARY KEY,
            expires_at timestamptz NOT NULL,
            ranking jsonb NOT NULL,
            matches jsonb NOT NULL,
            explanation jsonb
        )
    """)
    op.create_index("live_expiry", "live_snapshots", ["expires_at"])
    op.execute("""
        CREATE TABLE gemini_quota (
            singleton boolean PRIMARY KEY CHECK (singleton),
            next_call timestamptz NOT NULL
        )
    """)


def downgrade():
    op.drop_table("gemini_quota")
    op.drop_table("live_snapshots")
