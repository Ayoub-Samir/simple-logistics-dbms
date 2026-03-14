import json
import os
from pathlib import Path

import mysql.connector

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = BASE_DIR / "database_config.json"
EXAMPLE_CONFIG_PATH = BASE_DIR / "database_config.example.json"
ENV_VAR = "LOGISTICS_DB_CONFIG_PATH"


def resolve_config_path(config_path=None):
    if config_path:
        return Path(config_path)

    env_path = os.getenv(ENV_VAR)
    if env_path:
        return Path(env_path)

    if DEFAULT_CONFIG_PATH.exists():
        return DEFAULT_CONFIG_PATH

    return EXAMPLE_CONFIG_PATH


def load_config(config_path=None):
    path = resolve_config_path(config_path)
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def get_connection():
    config = load_config()
    return mysql.connector.connect(**config)


def fetch_all(query, params=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def execute(query, params=None):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()


def executemany(query, seq_params):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.executemany(query, seq_params)
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()
