"""Tiny Flask API for the CI/CD lesson.

Key design point: importing this module must have NO side effects.
Logging (which writes to a directory) is configured explicitly at startup
via configure_logging(), never at import time. That keeps the module safe
to import from pytest, linters, etc.
"""

import logging
import os

from flask import Flask, jsonify
import psycopg2
from psycopg2 import OperationalError

# --- Config from the environment (12-factor style) ---------------------------
# Default is the production path, but CI/containers can override it.
LOG_DIR = os.environ.get("LOG_DIR", "/var/log/app")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://localhost/app")

logger = logging.getLogger(__name__)
app = Flask(__name__)


def configure_logging():
    """Set up logging at STARTUP — not at import time.

    Falls back to stderr-only if LOG_DIR isn't writable, so a bad path
    degrades gracefully instead of crashing the process.
    """
    handlers = [logging.StreamHandler()]
    try:
        os.makedirs(LOG_DIR, exist_ok=True)          # <-- moved out of module scope
        handlers.append(logging.FileHandler(os.path.join(LOG_DIR, "app.log")))
    except OSError as exc:
        logger.warning("Log dir %s unusable (%s); using stderr only", LOG_DIR, exc)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=handlers,
    )


def get_connection():
    """Open a new DB connection. Patched out in unit tests."""
    return psycopg2.connect(DATABASE_URL)


@app.get("/api/health")
def health():
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
        return jsonify(status="ok", database="reachable"), 200
    except OperationalError:
        return jsonify(status="degraded", database="unreachable"), 503


@app.post("/api/visits")
def record_visit():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("INSERT INTO visits (ts) VALUES (now())")
        cursor.execute("SELECT count(*) FROM visits")
        count = cursor.fetchone()[0]
    conn.commit()
    return jsonify(count=count), 200


@app.get("/api/visits")
def get_visits():
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT count(*) FROM visits")
        count = cursor.fetchone()[0]
    return jsonify(count=count), 200


if __name__ == "__main__":
    configure_logging()
    logger.info("Starting app on :%s", os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))