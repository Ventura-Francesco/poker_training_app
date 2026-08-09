"""KPI calculations from the hand history stored in SQLite."""
import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'poker.db')


def _conn():
    return sqlite3.connect(DB_PATH)


def compute_kpis(session_id=None):
    """Return a dict of KPIs. If session_id is given, restrict to that session;
    otherwise compute over all recorded hands."""
    with _conn() as db:
        if session_id is None:
            hands = db.execute('SELECT * FROM hands ORDER BY created_at DESC').fetchall()
            decisions = db.execute('SELECT * FROM decisions').fetchall()
        else:
            hands = db.execute(
                'SELECT * FROM hands WHERE session_id=? ORDER BY created_at DESC',
                (session_id,)
            ).fetchall()
            decisions = db.execute(
                'SELECT d.* FROM decisions d JOIN hands h ON d.hand_id = h.id '
                'WHERE h.session_id=?', (session_id,)
            ).fetchall()

    if not hands:
        return {
            'hands_played': 0,
            'vpip': 0.0,
            'pfr': 0.0,
            'aggression_factor': 0.0,
            'ev_lost_per_hand': 0.0,
            'total_ev_lost': 0.0,
        }

    hand_ids = {row[0] for row in hands}
    n_hands = len(hands)

    # VPIP: hands where hero voluntarily put money in preflop
    vpip_hands = 0
    pfr_hands = 0
    for h in hands:
        hid = h[0]
        # decisions: (id, hand_id, street, action, amount, solver_action, solver_ev)
        preflop_decisions = [d for d in decisions if d[1] == hid and d[2] == 'preflop']
        actions = [d[3] for d in preflop_decisions]
        position = h[2]  # hero_position
        if position != 'BB' and any(a in ('call', 'raise', 'bet') for a in actions):
            vpip_hands += 1
        elif position == 'BB' and any(a == 'raise' for a in actions):
            vpip_hands += 1
        if any(a in ('raise', 'bet') for a in actions):
            pfr_hands += 1

    # Aggression factor: (bets + raises) / calls post-flop
    postflop = [d for d in decisions if d[2] != 'preflop']
    aggressive = sum(1 for d in postflop if d[3] in ('raise', 'bet'))
    passive = sum(1 for d in postflop if d[3] == 'call')
    af = round(aggressive / passive, 2) if passive > 0 else float(aggressive or 0)

    # EV lost: sum of (solver_ev - 0) for wrong decisions
    ev_data = [d for d in decisions if d[6] is not None]
    total_ev_lost = sum(d[6] for d in ev_data if d[6] < 0)

    return {
        'hands_played': n_hands,
        'vpip': round(vpip_hands / n_hands * 100, 1),
        'pfr': round(pfr_hands / n_hands * 100, 1),
        'aggression_factor': af,
        'ev_lost_per_hand': round(total_ev_lost / n_hands, 2) if n_hands else 0.0,
        'total_ev_lost': round(total_ev_lost, 2),
    }


def get_recent_hands(limit=20, session_id=None):
    """Return list of recent hands with summary info, optionally per session."""
    with _conn() as db:
        if session_id is None:
            hands = db.execute(
                'SELECT id, hero_position, hero_cards, board, pot_won, created_at '
                'FROM hands ORDER BY created_at DESC LIMIT ?', (limit,)
            ).fetchall()
        else:
            hands = db.execute(
                'SELECT id, hero_position, hero_cards, board, pot_won, created_at '
                'FROM hands WHERE session_id=? ORDER BY created_at DESC LIMIT ?',
                (session_id, limit)
            ).fetchall()
    return [
        {
            'id': r[0], 'position': r[1], 'cards': r[2],
            'board': r[3], 'pot_won': r[4], 'date': r[5],
        }
        for r in hands
    ]


def get_ev_over_time(session_id=None):
    """Return list of cumulative EV for charting, optionally per session."""
    with _conn() as db:
        if session_id is None:
            hands = db.execute(
                'SELECT id, pot_won FROM hands ORDER BY created_at ASC'
            ).fetchall()
        else:
            hands = db.execute(
                'SELECT id, pot_won FROM hands WHERE session_id=? ORDER BY created_at ASC',
                (session_id,)
            ).fetchall()
    cum = 0.0
    result = []
    for i, (hid, won) in enumerate(hands):
        cum += (won or 0)
        result.append({'hand': i + 1, 'cumulative_ev': round(cum, 2)})
    return result


def record_hand(session_id, position, hero_cards, board, pot_won):
    """Insert a completed hand and return its id."""
    with _conn() as db:
        cur = db.execute(
            'INSERT INTO hands (session_id, hero_position, hero_cards, board, pot_won) VALUES (?,?,?,?,?)',
            (session_id, position, ' '.join(hero_cards), ' '.join(board), pot_won)
        )
        db.commit()
        return cur.lastrowid


def record_decision(hand_id, street, action, amount, solver_action, solver_ev):
    with _conn() as db:
        db.execute(
            'INSERT INTO decisions (hand_id, street, action, amount, solver_action, solver_ev) VALUES (?,?,?,?,?,?)',
            (hand_id, street, action, amount, solver_action, solver_ev)
        )
        db.commit()
