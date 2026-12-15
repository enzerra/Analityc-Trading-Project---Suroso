"""Run the Xemem migrations using Neon's direct connection from Vercel."""

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

API = Path(__file__).resolve().parents[1] / "apps" / "api"


def main():
    address = os.getenv("DATABASE_URL_UNPOOLED")
    if not address:
        raise SystemExit(
            "Run with the Vercel environment connected to the Neon project."
        )
    url = make_url(address).set(drivername="postgresql+psycopg")
    if not url.host or not url.host.endswith(".neon.tech"):
        raise SystemExit("Expected the Neon direct database host.")
    os.chdir(API)
    sys.path.insert(0, str(API))
    engine = create_engine(url, hide_parameters=True)
    with engine.begin() as connection:
        config = Config(str(API / "alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        print(
            "Xemem schema",
            connection.scalar(text("SELECT version_num FROM alembic_version")),
        )


if __name__ == "__main__":
    main()
