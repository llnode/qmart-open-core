"""Database engine setup, SQLite concurrency/integrity PRAGMAs, and idempotent migrations.

Design notes for open-source contributors:
  - SQLite is the zero-config default, while PostgreSQL works via `QMART_DATABASE_URL`.
  - Every new SQLite connection enables `foreign_keys=ON` (so `ON DELETE CASCADE`
    and `SET NULL` constraints actually execute), `journal_mode=WAL` (concurrent
    readers + writers without blocking), and `busy_timeout=5000` (5 s retry on lock).
  - `ensure_schema_columns()` runs idempotent `ALTER TABLE ADD COLUMN` and
    `CREATE [UNIQUE] INDEX IF NOT EXISTS` statements so existing SQLite databases
    upgrade smoothly without requiring external migration tools.
"""
from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DATABASE_URL


class Base(DeclarativeBase):
    pass


def _make_engine(url: str):
    """Create a SQLAlchemy engine with safe SQLite defaults when using SQLite."""
    connect_args = {}
    is_sqlite = url.startswith("sqlite")
    if url.startswith("sqlite:///"):
        db_path = Path(url.removeprefix("sqlite:///"))
        if str(db_path) != ":memory:":
            db_path.parent.mkdir(parents=True, exist_ok=True)
        connect_args = {"check_same_thread": False}

    eng = create_engine(url, connect_args=connect_args, future=True)

    if is_sqlite:
        @event.listens_for(eng, "connect")
        def _configure_sqlite_connection(dbapi_conn, _connection_record) -> None:
            cursor = dbapi_conn.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA busy_timeout=5000")
                # WAL is unsupported on :memory: databases; safe no-op if unavailable.
                if ":memory:" not in url:
                    cursor.execute("PRAGMA journal_mode=WAL")
            finally:
                cursor.close()

    return eng


engine = _make_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def ensure_schema_columns() -> None:
    """Safely add newly introduced columns and unique indexes on existing SQLite DBs."""
    if not str(engine.url).startswith("sqlite"):
        return

    # Map of table -> list of (column_name, SQLite column DDL).
    migrations: dict[str, list[tuple[str, str]]] = {
        "users": [
            ("avatar_url", "VARCHAR(500)"),
            ("google_subject", "VARCHAR(255)"),
            ("auth_provider", "VARCHAR(32) NOT NULL DEFAULT 'email'"),
            ("token_version", "INTEGER NOT NULL DEFAULT 1"),
            ("is_active", "BOOLEAN NOT NULL DEFAULT 1"),
            ("preferred_locale", "VARCHAR(16)"),
        ],
        "app_listings": [
            ("hero_cover_url", "VARCHAR(500)"),
            ("hero_cover_source", "VARCHAR(16) NOT NULL DEFAULT 'none'"),
            ("source_type", "VARCHAR(32) NOT NULL DEFAULT 'github_release'"),
            ("permissions_json", "TEXT NOT NULL DEFAULT '[]'"),
            ("min_api_version", "INTEGER"),
            ("auto_publish_github", "BOOLEAN NOT NULL DEFAULT 0"),
            ("is_curated", "BOOLEAN NOT NULL DEFAULT 0"),
            ("release_tag_prefix", "VARCHAR(120)"),
            ("github_repo_id", "VARCHAR(64)"),
            ("is_claimed", "BOOLEAN NOT NULL DEFAULT 0"),
            ("claimed_at", "DATETIME"),
            ("claimed_by_user_id", "INTEGER"),
            ("killer_score", "INTEGER NOT NULL DEFAULT 0"),
            ("is_killer_app", "BOOLEAN NOT NULL DEFAULT 0"),
            ("github_stars", "INTEGER NOT NULL DEFAULT 0"),
            ("github_forks", "INTEGER NOT NULL DEFAULT 0"),
            ("community_rating", "REAL NOT NULL DEFAULT 0.0"),
            ("user_rating_avg", "REAL NOT NULL DEFAULT 0.0"),
            ("user_rating_count", "INTEGER NOT NULL DEFAULT 0"),
            ("composite_rating", "REAL NOT NULL DEFAULT 0.0"),
            ("developer_name_override", "VARCHAR(120)"),
            ("theme_color", "VARCHAR(16)"),
            ("appgallery_url", "VARCHAR(500)"),
            ("apptest_url", "VARCHAR(500)"),
            ("appgallery_regions_csv", "VARCHAR(255) NOT NULL DEFAULT ''"),
            ("apptest_regions_csv", "VARCHAR(255) NOT NULL DEFAULT ''"),
            ("last_checked_at", "DATETIME"),
            ("github_etag", "VARCHAR(128)"),
            ("i18n_json", "TEXT NOT NULL DEFAULT '{}'"),
        ],
        "app_releases": [
            ("package_kind", "VARCHAR(16) NOT NULL DEFAULT 'hap'"),
            ("is_signed", "BOOLEAN NOT NULL DEFAULT 0"),
            ("local_file_path", "VARCHAR(500)"),
            ("release_notes_i18n_json", "TEXT NOT NULL DEFAULT '{}'"),
        ],
        "explore_cards": [
            ("published_at", "DATETIME"),
            ("story_html", "TEXT"),
            ("history_sort_order", "INTEGER"),
            ("video_url", "VARCHAR(500)"),
            ("i18n_json", "TEXT NOT NULL DEFAULT '{}'"),
        ],
        "store_banners": [
            ("i18n_json", "TEXT NOT NULL DEFAULT '{}'"),
        ],
        "app_moderation_events": [
            ("resolved_at", "DATETIME"),
            ("resolved_by_user_id", "INTEGER"),
            ("resolution_note", "TEXT"),
        ],
        "push_subscriptions": [
            ("meow_nickname", "VARCHAR(128)"),
            ("meow_verified", "BOOLEAN NOT NULL DEFAULT 0"),
            ("meow_pending_nickname", "VARCHAR(128)"),
            ("meow_challenge_code_hash", "VARCHAR(128)"),
            ("meow_challenge_expires_at", "DATETIME"),
            ("meow_challenge_sent_at", "DATETIME"),
            ("meow_challenge_attempts", "INTEGER NOT NULL DEFAULT 0"),
        ],
        "email_notification_settings": [
            ("auto_send_on_claim", "BOOLEAN NOT NULL DEFAULT 0"),
        ],
        "client_installs": [
            ("last_ip", "VARCHAR(64) NOT NULL DEFAULT ''"),
            ("last_ip_recorded_at", "DATETIME"),
            ("country_code", "VARCHAR(8) NOT NULL DEFAULT ''"),
            ("opted_out", "BOOLEAN NOT NULL DEFAULT 0"),
        ],
        "app_claim_requests": [
            ("proof_url", "VARCHAR(500)"),
            ("official_contact_email", "VARCHAR(255)"),
            ("official_email_source", "VARCHAR(200)"),
            ("official_confirm_token", "VARCHAR(96)"),
            ("official_confirm_status", "VARCHAR(24) NOT NULL DEFAULT 'not_sent'"),
            ("official_confirm_sent_at", "DATETIME"),
            ("official_confirm_expires_at", "DATETIME"),
            ("official_confirmed_at", "DATETIME"),
            ("official_confirm_note", "TEXT"),
            ("previous_owner_user_id", "INTEGER"),
            ("previous_developer_name_override", "VARCHAR(120)"),
            ("revoked_at", "DATETIME"),
            ("revoked_by_user_id", "INTEGER"),
            ("revoke_reason", "TEXT"),
        ],
    }

    with engine.begin() as conn:
        added_columns: set[tuple[str, str]] = set()
        for table, cols in migrations.items():
            existing = {
                row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
            }
            if not existing:
                continue
            for col_name, col_ddl in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}"))
                    added_columns.add((table, col_name))

        # Inherit existing auto_send_on_publish setting once when auto_send_on_claim is first added.
        if ("email_notification_settings", "auto_send_on_claim") in added_columns:
            conn.execute(
                text(
                    "UPDATE email_notification_settings "
                    "SET auto_send_on_claim = auto_send_on_publish"
                )
            )

        # Ensure unique indexes exist even on databases upgraded via ALTER TABLE.
        user_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()}
        if "google_subject" in user_cols:
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_users_google_subject "
                    "ON users (google_subject) WHERE google_subject IS NOT NULL"
                )
            )

        claim_cols = {
            row[1] for row in conn.execute(text("PRAGMA table_info(app_claim_requests)")).fetchall()
        }
        if "official_confirm_token" in claim_cols:
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_app_claim_requests_official_confirm_token "
                    "ON app_claim_requests (official_confirm_token) "
                    "WHERE official_confirm_token IS NOT NULL"
                )
            )

        # Ensure index on client_installs.country_code for fast regional aggregation.
        install_cols = {
            row[1] for row in conn.execute(text("PRAGMA table_info(client_installs)")).fetchall()
        }
        if "country_code" in install_cols:
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_client_installs_country_code "
                    "ON client_installs (country_code)"
                )
            )
        if "last_ip_recorded_at" in install_cols:
            conn.execute(
                text(
                    "UPDATE client_installs SET last_ip_recorded_at = last_seen_at "
                    "WHERE last_ip != '' AND last_ip_recorded_at IS NULL"
                )
            )

        # Backfill published_at for existing published explore cards.
        explore_cols = {
            row[1] for row in conn.execute(text("PRAGMA table_info(explore_cards)")).fetchall()
        }
        if "published_at" in explore_cols:
            conn.execute(
                text(
                    "UPDATE explore_cards SET published_at = created_at "
                    "WHERE published_at IS NULL AND is_published = 1"
                )
            )


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency providing a request-scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
