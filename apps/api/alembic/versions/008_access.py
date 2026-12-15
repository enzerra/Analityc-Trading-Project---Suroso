"""Opaque app sessions and browser-bound wallet challenges."""

from alembic import op

revision = "008"
down_revision = "007"


def upgrade():
    op.execute("""
        CREATE TABLE login_sessions (
            token_hash varchar(64) PRIMARY KEY,
            owner_id varchar(64) NOT NULL REFERENCES demo_sessions(token_hash) ON DELETE CASCADE,
            method text NOT NULL,
            expires_at timestamptz NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE login_challenges (
            token_hash varchar(64) PRIMARY KEY,
            origin text NOT NULL,
            chain text NOT NULL,
            address text NOT NULL,
            message text NOT NULL,
            expires_at timestamptz NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE login_attempts (
            bucket varchar(64) PRIMARY KEY,
            attempts integer NOT NULL,
            expires_at timestamptz NOT NULL
        )
    """)
    for table in ("login_sessions", "login_challenges", "login_attempts"):
        op.create_index(f"{table}_expiry", table, ["expires_at"])


def downgrade():
    for table in ("login_sessions", "login_challenges", "login_attempts"):
        op.drop_table(table)
