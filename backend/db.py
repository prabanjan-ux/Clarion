# backend/db.py
"""
db.py

Postgres connection + schema initialization.
"""
import psycopg
from psycopg.rows import dict_row
from pgvector.psycopg import register_vector

from config import DATABASE_URL


def get_connection():
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)

    # Only register the vector type adapter if the extension actually
    # exists yet. On a brand-new database, init_db() below needs a
    # connection to CREATE EXTENSION vector in the first place --
    # calling register_vector() before that extension exists raises
    # "vector type not found in the database". Once the extension is
    # created (which happens once, ever, per database), this succeeds
    # on every connection from then on.
    try:
        register_vector(conn)
    except psycopg.ProgrammingError:
        conn.rollback()

    return conn


def init_db() -> None:
    """
    Creates the pgvector extension and all tables if they don't
    already exist. Safe to call on every app startup.
    """
    conn = get_connection()

    conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    conn.commit()

    # Now that the extension definitely exists, re-register on this
    # same connection so the rest of init_db() (and everything after)
    # has the vector type adapter available.
    register_vector(conn)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS repositories (
            id SERIAL PRIMARY KEY,
            user_id INTEGER REFERENCES users(id),
            name TEXT NOT NULL,
            source_url TEXT,
            is_public BOOLEAN DEFAULT FALSE,
            indexed_at TIMESTAMP,
            UNIQUE(user_id, name)
        );
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_sessions (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            repository_id INTEGER NOT NULL REFERENCES repositories(id),
            title TEXT,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id SERIAL PRIMARY KEY,
            session_id INTEGER NOT NULL REFERENCES chat_sessions(id),
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            sources_json TEXT,
            created_at TIMESTAMP DEFAULT NOW()
        );
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id SERIAL PRIMARY KEY,
            repository_id INTEGER NOT NULL REFERENCES repositories(id),
            chunk_id TEXT NOT NULL,
            file TEXT NOT NULL,
            symbol_name TEXT,
            symbol_type TEXT,
            start_line INTEGER,
            end_line INTEGER,
            code TEXT NOT NULL,
            embedding VECTOR(384)
        );
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS chunks_embedding_idx
            ON chunks USING hnsw (embedding vector_cosine_ops);
    """)

    conn.execute("""
        CREATE INDEX IF NOT EXISTS chunks_repository_id_idx
            ON chunks (repository_id);
    """)

    conn.commit()
    conn.close()