"""Bootstrap the private Windows cluster used by backsketch.ps1."""

import secrets
import socket
import subprocess
import sys

import psycopg
from psycopg import sql

from app.config import ROOT, Settings

LOCAL = ROOT / ".local"
BIN = LOCAL / "pgsql" / "bin"
DATA = LOCAL / "pgdata"
ADMIN = LOCAL / "pg-admin"
HOST, PORT = "127.0.0.1", 55432


def provision(password):
    with psycopg.connect(
        host=HOST,
        port=PORT,
        dbname="postgres",
        user="postgres",
        password=ADMIN.read_text(encoding="ascii").strip(),
        autocommit=True,
    ) as conn:
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname='backsketch'").fetchone():
            conn.execute(
                sql.SQL("CREATE ROLE backsketch LOGIN PASSWORD {}").format(sql.Literal(password))
            )
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname='backsketch'").fetchone():
            conn.execute("CREATE DATABASE backsketch OWNER backsketch")


def main(setup):
    env = ROOT / ".env"
    if setup and not env.exists() and not DATA.exists():
        with env.open("x", encoding="utf-8") as f:
            f.write(f"POSTGRES_PASSWORD={secrets.token_hex(32)}\nCOINGECKO_API_KEY=\n")
    settings = Settings()
    if settings.database_url or not settings.postgres_password:
        sys.exit("Mode lokal memerlukan POSTGRES_PASSWORD dan DATABASE_URL kosong.")

    if not (DATA / "PG_VERSION").exists():
        if not setup:
            sys.exit("Jalankan backsketch.ps1 setup untuk membuat database lokal.")
        if not ADMIN.exists():
            with ADMIN.open("x", encoding="ascii") as f:
                f.write(secrets.token_hex(32) + "\n")
        subprocess.run(
            [
                BIN / "initdb.exe",
                "-D",
                DATA,
                "-U",
                "postgres",
                "--auth=scram-sha-256",
                "--encoding=UTF8",
                "--locale=C",
                f"--pwfile={ADMIN}",
            ],
            check=True,
        )

    ctl = [BIN / "pg_ctl.exe", "-D", DATA]
    status = subprocess.run([*ctl, "status"], check=False, stdout=subprocess.DEVNULL)
    if status.returncode == 3:
        with socket.socket() as probe:
            probe.bind((HOST, PORT))
        subprocess.run(
            [*ctl, "-l", LOCAL / "postgres.log", "-o", f"-h {HOST} -p {PORT}", "-w", "start"],
            check=True,
        )
    else:
        status.check_returncode()

    if setup:
        provision(settings.postgres_password.get_secret_value())


if __name__ == "__main__":
    main(sys.argv[1] == "setup")
