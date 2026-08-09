"""Practice session persistence (SQLite-backed).

A *session* is a continuing sequence of hands against a fixed bot config. Its
live engine state (stacks, button, positions, current hand) is stored as JSON
in the `game_state` column so a session can be resumed exactly where it was
left, while completed hands live in the `hands` / `decisions` tables tagged
with the session id.
"""
import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'poker.db')


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def create_session(name, bot_config, game_state):
    """Create a new session row and return its id."""
    with _conn() as db:
        cur = db.execute(
            'INSERT INTO sessions (name, bot_config, game_state, status, updated_at) '
            'VALUES (?,?,?,?,CURRENT_TIMESTAMP)',
            (name, json.dumps(bot_config), json.dumps(game_state), 'active'),
        )
        db.commit()
        return cur.lastrowid


def save_state(session_id, game_state, status=None):
    """Persist the live game state (called after every action)."""
    with _conn() as db:
        if status is not None:
            db.execute(
                'UPDATE sessions SET game_state=?, status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?',
                (json.dumps(game_state), status, session_id),
            )
        else:
            db.execute(
                'UPDATE sessions SET game_state=?, updated_at=CURRENT_TIMESTAMP WHERE id=?',
                (json.dumps(game_state), session_id),
            )
        db.commit()


def get_session(session_id):
    with _conn() as db:
        row = db.execute('SELECT * FROM sessions WHERE id=?', (session_id,)).fetchone()
    return dict(row) if row else None


def get_state(session_id):
    """Return the deserialized live game state for a session, or None."""
    s = get_session(session_id)
    if s and s.get('game_state'):
        return json.loads(s['game_state'])
    return None


def get_bot_config(session_id):
    s = get_session(session_id)
    if s and s.get('bot_config'):
        return json.loads(s['bot_config'])
    return None


def list_sessions():
    """All sessions, newest activity first, with a hand count and net result."""
    with _conn() as db:
        rows = db.execute(
            '''SELECT s.id, s.name, s.status, s.created_at, s.updated_at,
                      (SELECT COUNT(*) FROM hands h WHERE h.session_id = s.id) AS hands_count,
                      (SELECT COALESCE(SUM(h.pot_won), 0) FROM hands h WHERE h.session_id = s.id) AS net_bb
               FROM sessions s
               ORDER BY s.updated_at DESC, s.id DESC'''
        ).fetchall()
    return [dict(r) for r in rows]


def delete_session(session_id):
    """Remove a session and all of its hands/decisions."""
    with _conn() as db:
        db.execute(
            'DELETE FROM decisions WHERE hand_id IN '
            '(SELECT id FROM hands WHERE session_id=?)', (session_id,)
        )
        db.execute('DELETE FROM hands WHERE session_id=?', (session_id,))
        db.execute('DELETE FROM sessions WHERE id=?', (session_id,))
        db.commit()
