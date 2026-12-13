from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

metadata = MetaData()
sessions = Table(
    "demo_sessions",
    metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("expires_at", DateTime(timezone=True), nullable=False, index=True),
)
coins = Table(
    "coins",
    metadata,
    Column("id", String, primary_key=True),
    Column("symbol", String, nullable=False),
    Column("name", String, nullable=False),
)


def identity():
    return [
        Column("coin_id", ForeignKey("coins.id"), primary_key=True),
        Column("currency", String, primary_key=True),
        Column("source", String, primary_key=True),
        Column("price_kind", String, primary_key=True),
    ]


prices = Table(
    "market_prices",
    metadata,
    *identity(),
    Column("date", Date, primary_key=True),
    Column("close_at", DateTime(timezone=True), nullable=False),
    *(Column(key, Float, nullable=False) for key in ["open", "high", "low", "close", "price"]),
    Column("fetched_at", DateTime(timezone=True), nullable=False),
)
ranges = Table(
    "market_sync_ranges",
    metadata,
    *identity(),
    Column("start", Date, primary_key=True),
    Column("end", Date, primary_key=True),
    Column("checked_at", DateTime(timezone=True), nullable=False),
    Column("gaps", ARRAY(Date), nullable=False),
)


strategies = Table(
    "strategies",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("owner_id", ForeignKey("demo_sessions.token_hash"), index=True),
    Column("name", String(80), nullable=False),
    Column("description", Text),
    Column("type", String, nullable=False),
    Column("request_key", Uuid),
    Column("input_hash", String(64)),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint(
        "(type='builtin' AND owner_id IS NULL) OR (type='custom' AND owner_id IS NOT NULL AND request_key IS NOT NULL)"
    ),
    UniqueConstraint("owner_id", "request_key"),
)
patterns = Table(
    "strategy_patterns",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("strategy_id", ForeignKey("strategies.id"), nullable=False),
    Column("direction", String, nullable=False),
    Column("version", Integer, nullable=False),
    Column("points", JSONB, nullable=False),
    Column("prediction", JSONB, nullable=False),
    Column("duration_days", Integer, nullable=False),
    Column("source_coin", ForeignKey("coins.id"), nullable=False),
    Column("source_start", Date),
    Column("source_end", Date),
    Column("rule_type", String, nullable=False),
    CheckConstraint("source_coin='solana' AND direction IN ('bullish','bearish') AND version>0"),
    UniqueConstraint("strategy_id", "direction", "version"),
)


runs = Table(
    "backtests",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("owner_id", ForeignKey("demo_sessions.token_hash"), nullable=False),
    Column("strategy_id", ForeignKey("strategies.id"), nullable=False),
    Column("idempotency_key", Uuid, nullable=False),
    Column("request_hash", String(64), nullable=False),
    Column("attempt_id", Uuid, nullable=False),
    Column("deadline_at", DateTime(timezone=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("finished_at", DateTime(timezone=True)),
    Column("status", String, nullable=False),
    Column("engine_version", String, nullable=False),
    Column("config", JSONB, nullable=False),
    Column("dataset_hash", String(64)),
    Column("dataset_snapshot", JSONB),
    Column("coverage", JSONB),
    Column("pattern_versions", JSONB),
    Column("summary", JSONB),
    Column("counts", JSONB),
    Column("warnings", JSONB),
    Column("error", JSONB),
    CheckConstraint("status IN ('running','failed','completed')"),
    UniqueConstraint("owner_id", "idempotency_key"),
)
run_patterns = Table(
    "backtest_patterns",
    metadata,
    Column("backtest_id", ForeignKey("backtests.id"), primary_key=True),
    Column("direction", String, primary_key=True),
    Column("pattern_id", ForeignKey("strategy_patterns.id"), nullable=False),
    Column("pattern_snapshot", JSONB, nullable=False),
)
matches = Table(
    "matches",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("backtest_id", ForeignKey("backtests.id"), nullable=False),
    Column("pattern_id", ForeignKey("strategy_patterns.id"), nullable=False),
    Column("direction", String, nullable=False),
    Column("start_date", Date, nullable=False),
    Column("confirmation_date", Date, nullable=False),
    Column("evaluation_date", Date, nullable=False),
    Column("score", Float, nullable=False),
    Column("confirmation_price", Float, nullable=False),
    Column("evaluation_price", Float),
    Column("return_pct", Float),
    Column("outcome", String, nullable=False),
    Column("reason", String),
    Column("evidence", JSONB, nullable=False),
    Column("in_sample", Boolean, nullable=False),
    Column("conflict", Boolean, nullable=False),
    Index("ix_match_order", "backtest_id", "direction", "confirmation_date"),
)
