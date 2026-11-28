import logging
import time

import psycopg2
from sqlalchemy import text

from core import settings
from core.db import engine
from core.errors import DatabaseConnectionError

logger = logging.getLogger("ecommerce_api")

if not logger.handlers:
    logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    formatter = logging.Formatter(
        "%(levelname)s - %(name)s - %(asctime)s - %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler("application.log")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)


def start_up_db():
    retries = 0
    max_retries = 3
    retry_delay = 5
    while retries < max_retries:
        try:
            conn = psycopg2.connect(settings.SQLALCHEMY_DATABASE_URL)
            conn.close()
            logger.info("Database connection successful")
            return
        except Exception as error:
            retries += 1
            logger.error(
                "Database connection failed (Attempts: %s/%s)", retries, max_retries
            )
            logger.error("Error: %s", error)
            time.sleep(retry_delay)
    logger.error(
        "Failed to establish database connection after %d attempts", max_retries
    )
    raise DatabaseConnectionError


def check_database_health() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)
        return False
