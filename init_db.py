"""Initialize the SQLite database. Run once before starting the app."""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'poker.db')
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT,
    bot_config  TEXT,
    game_state  TEXT,
    status      TEXT DEFAULT 'active',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hands (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      INTEGER REFERENCES sessions(id),
    hero_position   TEXT,
    hero_cards      TEXT,
    board           TEXT,
    pot_won         REAL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS decisions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    hand_id         INTEGER REFERENCES hands(id),
    street          TEXT,
    action          TEXT,
    amount          REAL,
    solver_action   TEXT,
    solver_ev       REAL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

def _columns(db, table):
    return {r[1] for r in db.execute(f'PRAGMA table_info({table})').fetchall()}


def migrate(db):
    """Add columns introduced after the first release to an existing DB."""
    cols = _columns(db, 'sessions')
    if 'name' not in cols:
        db.execute('ALTER TABLE sessions ADD COLUMN name TEXT')
    if 'game_state' not in cols:
        db.execute('ALTER TABLE sessions ADD COLUMN game_state TEXT')
    if 'status' not in cols:
        db.execute("ALTER TABLE sessions ADD COLUMN status TEXT DEFAULT 'active'")
    if 'updated_at' not in cols:
        # ALTER ADD COLUMN can't take a CURRENT_TIMESTAMP default; backfill instead.
        db.execute('ALTER TABLE sessions ADD COLUMN updated_at TIMESTAMP')
        db.execute('UPDATE sessions SET updated_at = created_at WHERE updated_at IS NULL')
    # Detach hands whose session no longer exists (e.g. legacy hands recorded
    # under the old fixed session_id=1) so they don't get absorbed by a new
    # session that happens to reuse that id. They stay in overall analytics.
    db.execute(
        'UPDATE hands SET session_id = NULL '
        'WHERE session_id IS NOT NULL '
        'AND session_id NOT IN (SELECT id FROM sessions)'
    )
    db.commit()


def init(db):
    """Create tables if missing and run migrations. Safe to call on startup."""
    db.executescript(SCHEMA)
    migrate(db)


if __name__ == '__main__':
    with sqlite3.connect(DB_PATH) as db:
        init(db)
    print(f"Database initialized at {DB_PATH}")
