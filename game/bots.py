"""Bot action selection. Each bot type skews GTO frequencies differently."""
import random
from solver.ranges import normalize_hand, get_preflop_recommendation, OPEN_RAISE_FREQ
from solver.evaluator import calc_equity


BOT_SKEW = {
    # (fold_mult, call_mult, raise_mult) — applied before renormalizing
    'gto':    (1.0, 1.0, 1.0),
    'fish':   (0.3, 2.5, 0.8),   # calls too much, folds too little
    'nit':    (2.0, 0.5, 0.5),   # folds too much, rarely raises
    'aggro':  (0.7, 0.5, 2.5),   # raises a lot
    'random': (1.0, 1.0, 1.0),   # overridden below
}


def _weighted_choice(actions, weights):
    total = sum(weights)
    if total == 0:
        return actions[0]
    r = random.random() * total
    cum = 0.0
    for a, w in zip(actions, weights):
        cum += w
        if r <= cum:
            return a
    return actions[-1]


def _skew(probs, bot_type):
    fm, cm, rm = BOT_SKEW.get(bot_type, (1.0, 1.0, 1.0))
    fold  = probs.get('fold', 0) * fm
    call  = probs.get('call', 0) * cm
    raise_ = (probs.get('raise', 0) + probs.get('3bet', 0)) * rm
    total = fold + call + raise_
    if total == 0:
        return 'fold', 0
    fold /= total; call /= total; raise_ /= total
    chosen = _weighted_choice(['fold', 'call', 'raise'], [fold, call, raise_])
    return chosen, probs.get('raise_size', 2.5)


def get_bot_action(state, player_idx):
    """Return (action, amount) for a bot player."""
    player = state['players'][player_idx]
    bot_type = player.get('bot_type', 'gto')
    hole_cards = player['hole_cards']
    position = player['position']
    street = state['street']
    current_bet = state['current_bet']
    player_bet = player['current_bet']
    stack = player['stack']
    board = state['board']

    if bot_type == 'random':
        from game.engine import get_valid_actions
        valid = get_valid_actions(state)
        action = random.choice(valid)
        amount = current_bet * 2.5 if action == 'raise' else 0
        return action, amount

    # --- Preflop ---
    if street == 'preflop':
        hk = normalize_hand(hole_cards[0], hole_cards[1])
        if current_bet <= 1.0:
            situation = 'open'
        elif position == 'BB':
            situation = 'bb_vs_raise'
        else:
            situation = 'facing_raise'

        probs = get_preflop_recommendation(hk, position, situation)
        action, raise_size = _skew(probs, bot_type)

        if action == 'fold' and current_bet == player_bet:
            action = 'check'
        if action == 'call' and current_bet == player_bet:
            action = 'check'
        if action == 'raise' and stack + player_bet < current_bet * 1.5:
            action = 'call'

        amount = current_bet * 2.5 if action == 'raise' else 0
        return action, amount

    # --- Post-flop equity-based ---
    equity = calc_equity(hole_cards, board, n_opponents=len([
        p for p in state['players'] if p['is_active'] and not p['is_human']
    ]), n_sims=200)

    pot = state['pot']
    pot_odds = (current_bet - player_bet) / (pot + current_bet - player_bet + 0.001)

    if current_bet == player_bet:
        # No bet to call — check or bet
        if equity > 0.65:
            bet_size = round(pot * 0.7, 1)
            action, amount = 'raise', bet_size
        elif equity > 0.45:
            action, amount = 'check', 0
        else:
            action, amount = 'check', 0
    else:
        if equity > pot_odds + 0.15:
            if equity > 0.7:
                raise_size = round(current_bet * 2.5, 1)
                action, amount = 'raise', raise_size
            else:
                action, amount = 'call', 0
        elif equity > pot_odds:
            action, amount = 'call', 0
        else:
            action, amount = 'fold', 0

    # Apply bot type skew post-flop
    if bot_type == 'fish' and action == 'fold':
        action = 'call'
    elif bot_type == 'nit' and action == 'raise':
        action = 'call'
    elif bot_type == 'aggro' and action == 'check' and equity > 0.35:
        action, amount = 'raise', round(pot * 0.8, 1)

    # Ensure valid
    if action == 'check' and current_bet != player_bet:
        action = 'call'

    return action, amount
