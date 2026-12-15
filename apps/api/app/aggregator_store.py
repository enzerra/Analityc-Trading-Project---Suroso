"""Short-lived, public market results shared by Xemem function instances."""

from sqlalchemy import text


class LiveStore:
    def __init__(self, engine):
        self.engine = engine

    def save(self, snapshot_id, ranking, matches, ttl):
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM live_snapshots WHERE expires_at <= now()"))
            conn.execute(
                text("""
                    INSERT INTO live_snapshots (id, expires_at, ranking, matches)
                    VALUES (:id, now() + make_interval(secs => :ttl),
                            cast(:ranking AS jsonb), cast(:matches AS jsonb))
                    ON CONFLICT DO NOTHING
                """),
                {"id": snapshot_id, "ranking": ranking, "matches": matches, "ttl": ttl},
            )

    def load(self, snapshot_id):
        with self.engine.connect() as conn:
            return conn.execute(
                text("""
                    SELECT ranking, matches, explanation FROM live_snapshots
                    WHERE id = :id AND expires_at > now()
                """),
                {"id": snapshot_id},
            ).first()

    def reserve(self, seconds=60):
        # A single conditional upsert also serializes concurrent cold starts.
        with self.engine.begin() as conn:
            return conn.scalar(
                text("""
                    INSERT INTO gemini_quota VALUES (true, now() + make_interval(secs => :seconds))
                    ON CONFLICT (singleton) DO UPDATE SET next_call = excluded.next_call
                    WHERE gemini_quota.next_call <= now()
                    RETURNING true
                """),
                {"seconds": seconds},
            )

    def explain(self, snapshot_id, result):
        with self.engine.begin() as conn:
            conn.execute(
                text("UPDATE live_snapshots SET explanation = cast(:data AS jsonb) WHERE id = :id"),
                {"id": snapshot_id, "data": result},
            )
