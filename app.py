"""Main Flask application."""
import json
import os
import secrets
import sqlite3
from datetime import datetime

from flask import Flask, render_template, request, jsonify, session, redirect, url_for

from solver.ranges import (
    normalize_hand, get_preflop_recommendation, POSITIONS_ORDER,
    parse_action_history, recommend_with_history, infer_preflop_situation,
    summarize_facing_bet,
)
from solver.evaluator import calc_equity, hand_description
from game.engine import new_game, next_hand, process_action, get_valid_actions, safe_state_for_hero
from game.bots import get_bot_action
from analytics.kpis import compute_kpis, get_recent_hands, get_ev_over_time, record_hand, record_decision
import store
from init_db import DB_PATH, init as _init_db

SECRET_KEY_PATH = os.path.join(os.path.dirname(__file__), 'data', 'secret_key')


def _load_secret_key():
    """Return the session-signing key.

    Prefers the SECRET_KEY environment variable (use this in any deployment).
    Otherwise falls back to a locally generated key persisted in data/, which
    is gitignored — the key must stay stable across restarts so that saved
    sessions remain resumable, so a fresh random key per launch won't do.
    """
    key = os.environ.get('SECRET_KEY')
    if key:
        return key

    if os.path.exists(SECRET_KEY_PATH):
        with open(SECRET_KEY_PATH, encoding='utf-8') as f:
            key = f.read().strip()
            if key:
                return key

    key = secrets.token_hex(32)
    os.makedirs(os.path.dirname(SECRET_KEY_PATH), exist_ok=True)
    with open(SECRET_KEY_PATH, 'w', encoding='utf-8') as f:
        f.write(key)
    return key


app = Flask(__name__)
app.secret_key = _load_secret_key()

# Ensure DB exists (and is migrated) on startup
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
with sqlite3.connect(DB_PATH) as _db:
    _init_db(_db)


# ── Current-session-backed game state ──────────────────────────────────────
# The live game state lives in the DB, keyed by the current session id (stored
# in the browser cookie). This makes sessions resumable and survives restarts.

def _current_sid():
    return session.get('current_session_id')


def _set_current_sid(sid):
    session['current_session_id'] = sid


def _clear_current_sid():
    session.pop('current_session_id', None)


def _save_state(state, status=None):
    sid = _current_sid()
    if sid is not None:
        store.save_state(sid, state, status=status)


def _load_state():
    sid = _current_sid()
    if sid is None:
        return None
    state = store.get_state(sid)
    if state is None:
        # Stale cookie pointing at a deleted session — reset.
        _clear_current_sid()
    return state


# ── Page 1: Solver ─────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect(url_for('solver_page'))


def _analyze_spot(c1, c2, position, street, board, history_text,
                  situation_fallback, pot_odds_input=0.0):
    """Core solver analysis, shared by manual entry and 'load from practice'.

    Uses the full action history so far to determine the exact spot (open vs
    facing a raise / 3-bet, or facing a bet postflop) before recommending."""
    hk = normalize_hand(c1, c2)
    history = parse_action_history(history_text)

    if street == 'preflop':
        if history:
            rec, situation, note = recommend_with_history(hk, position, history)
        else:
            situation = situation_fallback
            rec = get_preflop_recommendation(hk, position, situation)
            note = None
        equity = calc_equity([c1, c2], [], n_opponents=1, n_sims=400)
        return {
            'hand_key': hk, 'recommendation': rec,
            'equity': round(equity * 100, 1), 'street': 'preflop',
            'hand_desc': '', 'situation': situation, 'advice': note,
            'history': history,
        }

    # Post-flop — equity based, refined by whether the hero faces a bet.
    equity = calc_equity([c1, c2], board, n_opponents=1, n_sims=400)
    desc = hand_description([c1, c2], board)
    facing = summarize_facing_bet(history, street) if history else None
    prefix = ''
    if facing:
        prefix = (f"Facing a {facing['action']}"
                  + (f" from {facing['position']}" if facing.get('position') else '')
                  + ". ")
    if equity > 0.65:
        rec = {'fold': 0.0, 'call': 0.2, 'raise': 0.8, 'raise_size': 'pot'}
        advice = 'Strong hand — bet/raise for value.'
    elif equity > 0.5:
        rec = {'fold': 0.1, 'call': 0.5, 'raise': 0.4, 'raise_size': '2/3 pot'}
        advice = 'Good equity — bet or call depending on position.'
    elif equity > pot_odds_input / 100 + 0.05:
        rec = {'fold': 0.1, 'call': 0.9, 'raise': 0.0, 'raise_size': ''}
        advice = 'Enough equity to call. Consider implied odds.'
    else:
        rec = {'fold': 0.9, 'call': 0.1, 'raise': 0.0, 'raise_size': ''}
        advice = 'Insufficient equity — lean towards folding.'
    return {
        'hand_key': hk, 'recommendation': rec,
        'equity': round(equity * 100, 1), 'street': street,
        'hand_desc': desc, 'advice': prefix + advice, 'history': history,
    }


@app.route('/solver', methods=['GET', 'POST'])
def solver_page():
    result = None
    form = {}

    if request.method == 'GET' and request.args.get('from_practice'):
        # Load the current practice hand (that hand only) into the solver.
        form, result = _load_practice_hand_into_solver()
    elif request.method == 'POST':
        form = request.form.to_dict()
        c1 = form.get('card1', '').strip()
        c2 = form.get('card2', '').strip()
        position = form.get('position', 'BTN')
        situation = form.get('situation', 'open')
        street = form.get('street', 'preflop')
        board_raw = form.get('board', '').strip()
        board = [b.strip() for b in board_raw.split() if b.strip()] if board_raw else []
        history_text = form.get('action_history', '')
        pot_odds_input = float(form.get('pot_odds', 0) or 0)

        if c1 and c2:
            try:
                result = _analyze_spot(c1, c2, position, street, board,
                                       history_text, situation, pot_odds_input)
            except Exception as e:
                result = {'error': str(e)}

    ranks = list('AKQJT98765432')
    suits = ['h', 'd', 'c', 's']
    return render_template('page1_solver.html',
                           result=result, form=form,
                           positions=POSITIONS_ORDER, ranks=ranks, suits=suits,
                           has_practice_hand=_load_state() is not None)


def _history_text_from_state(state):
    """Render the current hand's structured action history as editable text."""
    lines = []
    for a in state.get('action_history', []):
        pos = a.get('position', '')
        act = a.get('action', '')
        if act == 'post':
            continue  # blinds are implied
        amt = a.get('amount', 0)
        if act in ('raise', 'bet', '3bet', '4bet', 'call') and amt:
            lines.append(f"{pos} {act} {amt:g}")
        else:
            lines.append(f"{pos} {act}")
    return '\n'.join(lines)


def _load_practice_hand_into_solver():
    """Build a solver form + result from the current practice hand."""
    state = _load_state()
    if not state:
        return {}, None
    hero = next(p for p in state['players'] if p['is_human'])
    c1, c2 = hero['hole_cards'][0], hero['hole_cards'][1]
    if c1 in ('??', '') or c2 in ('??', ''):
        return {}, None
    position = hero['position']
    street = state['street']
    board = state['board']
    history_text = _history_text_from_state(state)

    form = {
        'card1': c1, 'card2': c2,
        'rank1': c1[0], 'suit1': c1[1], 'rank2': c2[0], 'suit2': c2[1],
        'position': position, 'street': street,
        'board': ' '.join(board), 'action_history': history_text,
    }
    try:
        result = _analyze_spot(c1, c2, position, street, board, history_text,
                               'open')
    except Exception as e:
        result = {'error': str(e)}
    return form, result


# ── Page 2: Practice ──────────────────────────────────────────────────────

@app.route('/practice')
def practice_page():
    state = _load_state()
    safe = safe_state_for_hero(state) if state else None
    bot_options = ['gto', 'fish', 'nit', 'aggro', 'random']
    sessions = store.list_sessions()
    return render_template('page2_practice.html', state=safe,
                           bot_options=bot_options, sessions=sessions,
                           current_sid=_current_sid())


@app.route('/practice/new', methods=['POST'])
def new_hand():
    """Start a brand-new session. The previous one is already persisted in the
    DB, so it stays available in the session list."""
    n_players = int(request.form.get('n_players', 6))
    stack = float(request.form.get('stack', 100))
    bot_types = []
    for i in range(1, n_players):
        bt = request.form.get(f'bot_{i}', 'gto')
        bot_types.append(bt)
    state = new_game(n_players=n_players, stack_bb=stack, hero_seat=0, bot_types=bot_types)
    # Let bots act before hero if hero is not first
    state = _run_bots_until_hero(state)

    bot_config = {'n_players': n_players, 'starting_stack': stack, 'bot_types': bot_types}
    name = 'Session ' + datetime.now().strftime('%Y-%m-%d %H:%M')
    sid = store.create_session(name, bot_config, state)
    _set_current_sid(sid)
    _maybe_record(state)  # rare: all folded to hero's blind before hero acted
    store.save_state(sid, state)
    return redirect(url_for('practice_page'))


@app.route('/practice/resume/<int:sid>', methods=['POST'])
def resume_session(sid):
    """Continue a previous session from its stored stacks/positions/history."""
    if store.get_session(sid):
        _set_current_sid(sid)
    return redirect(url_for('practice_page'))


@app.route('/practice/delete/<int:sid>', methods=['POST'])
def delete_session_route(sid):
    store.delete_session(sid)
    if _current_sid() == sid:
        _clear_current_sid()
    return redirect(url_for('practice_page'))


@app.route('/practice/menu', methods=['POST'])
def practice_menu():
    """Leave the current session and return to the session chooser."""
    _clear_current_sid()
    return redirect(url_for('practice_page'))


@app.route('/practice/action', methods=['POST'])
def hero_action():
    state = _load_state()
    if not state or state['is_complete']:
        return redirect(url_for('practice_page'))

    action = request.form.get('action', 'fold')
    amount = float(request.form.get('amount', 0) or 0)

    # Record solver recommendation before acting
    hero = next(p for p in state['players'] if p['is_human'])
    hk = normalize_hand(hero['hole_cards'][0], hero['hole_cards'][1])
    position = hero['position']
    street = state['street']
    if street == 'preflop':
        # Use the full action history so far to pin down the exact spot.
        situation, _n, _agg = infer_preflop_situation(
            state.get('action_history', []), position)
        solver_rec = get_preflop_recommendation(hk, position, situation)
        best_solver = max(solver_rec, key=lambda k: solver_rec[k] if k != 'raise_size' else -1)
    else:
        best_solver = 'check'

    state['pending_decisions'].append({
        'street': street, 'action': action,
        'amount': amount, 'solver_action': best_solver, 'solver_ev': None,
    })

    state = process_action(state, action, amount)
    # The hand may complete on the hero's action or while the bots finish it —
    # run the bots (no-op if already complete) then record once.
    state = _run_bots_until_hero(state)
    _maybe_record(state)

    _save_state(state)
    return redirect(url_for('practice_page'))


@app.route('/practice/next', methods=['POST'])
def next_hand_route():
    """Continue the session: deal the next hand with a rotated button."""
    state = _load_state()
    if not state or not state['is_complete']:
        return redirect(url_for('practice_page'))

    state = next_hand(state)
    # Let bots act before hero if hero is not first to act this hand
    state = _run_bots_until_hero(state)
    _maybe_record(state)  # in case everyone folds around to the hero's blind
    _save_state(state)
    return redirect(url_for('practice_page'))


def _maybe_record(state):
    """Persist a completed hand exactly once, wherever completion happened."""
    if state.get('is_complete') and not state.get('hand_recorded'):
        _handle_hand_complete(state)
        state['hand_recorded'] = True


def _run_bots_until_hero(state):
    """Keep running bot actions until it's the hero's turn or hand is over."""
    max_iterations = 30
    for _ in range(max_iterations):
        if state['is_complete']:
            break
        idx = state['action_on']
        player = state['players'][idx]
        if player['is_human']:
            break
        if not player['is_active']:
            # Skip to next
            from game.engine import _next_active
            state['action_on'] = _next_active(state, idx)
            continue
        bot_action, bot_amount = get_bot_action(state, idx)
        state = process_action(state, bot_action, bot_amount)
    return state


def _handle_hand_complete(state):
    """Persist completed hand to DB."""
    hero = next(p for p in state['players'] if p['is_human'])
    # Calculate hero profit: final stack - initial stack (approximated)
    # We don't track initial per-hand stack, so use a simple approach
    pot_won = state['pot'] if state['winner'] and 'Hero' in state['winner'] else 0
    hand_id = record_hand(
        session_id=_current_sid(),
        position=hero['position'],
        hero_cards=hero['hole_cards'],
        board=state['board'],
        pot_won=pot_won - hero.get('total_invested', 0),
    )
    for d in state.get('pending_decisions', []):
        record_decision(hand_id, d['street'], d['action'], d['amount'],
                        d['solver_action'], d['solver_ev'])


# ── Page 3: Analytics ─────────────────────────────────────────────────────

@app.route('/analytics')
def analytics_page():
    sel = request.args.get('session', 'all')
    session_id = None
    if sel not in ('all', '', None):
        try:
            session_id = int(sel)
        except ValueError:
            session_id = None

    kpis = compute_kpis(session_id)
    hands = get_recent_hands(50, session_id)
    ev_chart = get_ev_over_time(session_id)
    gto_baseline = {'vpip': 24.0, 'pfr': 18.0, 'aggression_factor': 2.5}
    sessions = store.list_sessions()
    return render_template('page3_analytics.html',
                           kpis=kpis, hands=hands,
                           ev_chart=json.dumps(ev_chart),
                           gto_baseline=gto_baseline,
                           sessions=sessions,
                           selected_session=(str(session_id) if session_id else 'all'))


if __name__ == '__main__':
    app.run(debug=True, port=5000)
