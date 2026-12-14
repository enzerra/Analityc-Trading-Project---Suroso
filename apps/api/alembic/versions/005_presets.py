"""Add seven immutable OHLC families. Existing templates and match scores are preserved."""

from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "005"
down_revision = "004"

FAMILIES = [
    (
        "Support / Resistance",
        "Pantulan support atau penolakan resistance setelah pengujian ulang.",
        30,
        "support_bounce",
        "resistance_rejection",
    ),
    (
        "Breakout / Breakdown",
        "Penutupan pertama melewati zona dari dua puncak atau dua lembah.",
        30,
        "resistance_breakout",
        "support_breakdown",
    ),
    (
        "Breakout Retest",
        "Uji pertama zona yang ditembus dalam tujuh hari berikutnya.",
        37,
        "bullish_retest",
        "bearish_retest",
    ),
    (
        "Ascending / Descending Triangle",
        "Penembusan setelah dua lembah naik atau dua puncak turun.",
        30,
        "ascending_triangle",
        "descending_triangle",
    ),
    (
        "Triple Bottom / Top",
        "Tiga ekstrem sejajar dan penembusan kedua ekstrem pemisah.",
        30,
        "triple_bottom",
        "triple_top",
    ),
    (
        "Engulfing",
        "Badan candle baru meliputi badan candle berlawanan sebelumnya.",
        1,
        "bullish_engulfing",
        "bearish_engulfing",
    ),
    (
        "Pin Bar",
        "Sumbu dominan sedikitnya dua pertiga rentang candle.",
        0,
        "bullish_pin_bar",
        "bearish_pin_bar",
    ),
]


def upgrade():
    op.alter_column("matches", "score", existing_type=sa.Float(), nullable=True)
    strategies = sa.table(
        "strategies",
        sa.column("id", sa.Uuid),
        sa.column("name", sa.String),
        sa.column("description", sa.Text),
        sa.column("type", sa.String),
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
    for i, (name, desc, history, up, down) in enumerate(FAMILIES, 3):
        sid = UUID(int=i)
        op.bulk_insert(
            strategies, [{"id": sid, "name": name, "description": desc, "type": "builtin"}]
        )
        op.bulk_insert(
            patterns,
            [
                {
                    "id": UUID(int=i * 10 + j),
                    "strategy_id": sid,
                    "direction": "bearish" if j else "bullish",
                    "version": 1,
                    "source_coin": "solana",
                    "rule_type": rule,
                    "points": [],
                    "duration_days": history,
                    "prediction": {"direction": "down" if j else "up"},
                }
                for j, rule in enumerate((up, down))
            ],
        )


def downgrade():
    # Foreign keys protect all templates that have been used in a backtest.
    for i in range(3, 10):
        op.execute(f"DELETE FROM strategy_patterns WHERE strategy_id='{UUID(int=i)}'")
        op.execute(f"DELETE FROM strategies WHERE id='{UUID(int=i)}'")
    op.alter_column("matches", "score", existing_type=sa.Float(), nullable=False)
