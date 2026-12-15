"""Bounded CoinGecko cache shared across Vercel workers."""

from alembic import op

revision = "007"
down_revision = "006"


def upgrade():
    op.execute("""
        CREATE TABLE solana_pool_cache (
            name text PRIMARY KEY,
            payload jsonb,
            refresh_after timestamptz NOT NULL
        )
    """)


def downgrade():
    op.drop_table("solana_pool_cache")
