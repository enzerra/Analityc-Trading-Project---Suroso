"""Seed immutable v1 patterns. The prices in this migration are synthetic."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "004"
down_revision = "003"

FAMILIES = [
    (
        "Double Top / Bottom",
        [
            ("double_bottom", [105, 96, 90, 95, 100, 95, 90, 97, 102]),
            ("double_top", [95, 104, 110, 105, 100, 105, 110, 103, 98]),
        ],
    ),
    (
        "Head & Shoulders / Inverse",
        [
            ("inverse_head_shoulders", [105, 95, 100, 85, 100, 95, 102]),
            ("head_shoulders", [95, 105, 100, 115, 100, 105, 98]),
        ],
    ),
]


def upgrade():
    strategies = sa.table(
        "strategies",
        sa.column("id", sa.Uuid),
        sa.column("type", sa.String),
        sa.column("name", sa.String),
    )
    patterns = sa.table(
        "strategy_patterns",
        sa.column("id", sa.Uuid),
        sa.column("strategy_id", sa.Uuid),
        sa.column("direction", sa.String),
        sa.column("version", sa.Integer),
        sa.column("source_coin", sa.String),
        sa.column("rule_type", sa.String),
        sa.column("points", JSONB),
        sa.column("prediction", JSONB),
        sa.column("duration_days", sa.Integer),
    )
    for i, (name, rules) in enumerate(FAMILIES, 1):
        sid = UUID(int=i)
        op.bulk_insert(strategies, [{"id": sid, "type": "builtin", "name": name}])
        for j, (rule, values) in enumerate(rules):
            op.bulk_insert(
                patterns,
                [
                    {
                        "id": UUID(int=10 * i + j),
                        "strategy_id": sid,
                        "version": 1,
                        "direction": "bearish" if j else "bullish",
                        "source_coin": "solana",
                        "rule_type": rule,
                        "points": [{"t": t, "p": p} for t, p in enumerate(values)],
                        "duration_days": len(values) - 1,
                        "prediction": {"direction": "down" if j else "up"},
                    }
                ],
            )


def downgrade():
    # FK restrictions prevent deleting templates that are still referenced by a run.
    for i in (1, 2):
        op.execute(f"DELETE FROM strategy_patterns WHERE strategy_id='{UUID(int=i)}'")
        op.execute(f"DELETE FROM strategies WHERE id='{UUID(int=i)}'")
