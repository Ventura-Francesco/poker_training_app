"""Pre-computed approximate GTO preflop ranges for 6-max cash, 100BB, 2.5x open."""

RANKS = 'AKQJT98765432'

def normalize_hand(c1, c2):
    """Convert two card strings (e.g. 'Ah', 'Kd') to a hand key like 'AKo', 'AKs', 'AA'."""
    r1, s1 = c1[0].upper(), c1[1].lower()
    r2, s2 = c2[0].upper(), c2[1].lower()
    if RANKS.index(r1) > RANKS.index(r2):
        r1, s1, r2, s2 = r2, s2, r1, s1
    if r1 == r2:
        return r1 + r2
    return r1 + r2 + ('s' if s1 == s2 else 'o')


# Open-raise frequencies by position (6-max, first to act, no limpers)
# {hand_key: probability_of_raising} — omitted = 0 (fold)
OPEN_RAISE_FREQ = {
    'UTG': {
        'AA': 1.0, 'KK': 1.0, 'QQ': 1.0, 'JJ': 1.0, 'TT': 1.0,
        '99': 0.9, '88': 0.7, '77': 0.5, '66': 0.4,
        'AKs': 1.0, 'AQs': 1.0, 'AJs': 1.0, 'ATs': 0.9,
        'A9s': 0.7, 'A8s': 0.6, 'A7s': 0.5, 'A5s': 0.8, 'A4s': 0.6, 'A3s': 0.5,
        'KQs': 1.0, 'KJs': 0.9, 'KTs': 0.7, 'K9s': 0.5,
        'QJs': 0.9, 'QTs': 0.7, 'Q9s': 0.5,
        'JTs': 0.8, 'J9s': 0.5,
        'T9s': 0.7, 'T8s': 0.5,
        '98s': 0.6, '97s': 0.4,
        '87s': 0.5,
        'AKo': 1.0, 'AQo': 1.0, 'AJo': 0.7, 'ATo': 0.5,
        'KQo': 0.9, 'KJo': 0.5,
        'QJo': 0.5,
    },
    'HJ': {
        'AA': 1.0, 'KK': 1.0, 'QQ': 1.0, 'JJ': 1.0, 'TT': 1.0,
        '99': 1.0, '88': 0.8, '77': 0.7, '66': 0.6, '55': 0.5, '44': 0.4, '33': 0.3,
        'AKs': 1.0, 'AQs': 1.0, 'AJs': 1.0, 'ATs': 1.0,
        'A9s': 0.9, 'A8s': 0.8, 'A7s': 0.7, 'A6s': 0.6,
        'A5s': 0.9, 'A4s': 0.7, 'A3s': 0.6, 'A2s': 0.5,
        'KQs': 1.0, 'KJs': 1.0, 'KTs': 0.9, 'K9s': 0.7, 'K8s': 0.5,
        'QJs': 1.0, 'QTs': 0.9, 'Q9s': 0.7, 'Q8s': 0.5,
        'JTs': 1.0, 'J9s': 0.7, 'J8s': 0.5,
        'T9s': 0.9, 'T8s': 0.7,
        '98s': 0.8, '97s': 0.6,
        '87s': 0.7, '86s': 0.5,
        '76s': 0.6, '75s': 0.4,
        '65s': 0.5,
        'AKo': 1.0, 'AQo': 1.0, 'AJo': 0.9, 'ATo': 0.7, 'A9o': 0.5,
        'KQo': 1.0, 'KJo': 0.7, 'KTo': 0.5,
        'QJo': 0.7, 'QTo': 0.5,
        'JTo': 0.5,
    },
    'CO': {
        'AA': 1.0, 'KK': 1.0, 'QQ': 1.0, 'JJ': 1.0, 'TT': 1.0,
        '99': 1.0, '88': 1.0, '77': 1.0, '66': 0.9, '55': 0.8, '44': 0.6, '33': 0.5, '22': 0.4,
        'AKs': 1.0, 'AQs': 1.0, 'AJs': 1.0, 'ATs': 1.0,
        'A9s': 1.0, 'A8s': 1.0, 'A7s': 0.9, 'A6s': 0.8,
        'A5s': 1.0, 'A4s': 0.9, 'A3s': 0.8, 'A2s': 0.7,
        'KQs': 1.0, 'KJs': 1.0, 'KTs': 1.0, 'K9s': 0.9, 'K8s': 0.7, 'K7s': 0.6, 'K6s': 0.5,
        'QJs': 1.0, 'QTs': 1.0, 'Q9s': 0.8, 'Q8s': 0.6, 'Q7s': 0.5,
        'JTs': 1.0, 'J9s': 0.8, 'J8s': 0.6, 'J7s': 0.5,
        'T9s': 1.0, 'T8s': 0.8, 'T7s': 0.6,
        '98s': 1.0, '97s': 0.7, '96s': 0.5,
        '87s': 0.9, '86s': 0.6,
        '76s': 0.8, '75s': 0.5,
        '65s': 0.7, '64s': 0.5,
        '54s': 0.6,
        'AKo': 1.0, 'AQo': 1.0, 'AJo': 1.0, 'ATo': 0.9, 'A9o': 0.6, 'A8o': 0.5, 'A7o': 0.4,
        'KQo': 1.0, 'KJo': 0.8, 'KTo': 0.6,
        'QJo': 0.8, 'QTo': 0.5,
        'JTo': 0.7, 'J9o': 0.4,
        'T9o': 0.5,
    },
    'BTN': {
        'AA': 1.0, 'KK': 1.0, 'QQ': 1.0, 'JJ': 1.0, 'TT': 1.0,
        '99': 1.0, '88': 1.0, '77': 1.0, '66': 1.0, '55': 1.0,
        '44': 0.8, '33': 0.7, '22': 0.6,
        'AKs': 1.0, 'AQs': 1.0, 'AJs': 1.0, 'ATs': 1.0,
        'A9s': 1.0, 'A8s': 1.0, 'A7s': 1.0, 'A6s': 1.0,
        'A5s': 1.0, 'A4s': 1.0, 'A3s': 1.0, 'A2s': 1.0,
        'KQs': 1.0, 'KJs': 1.0, 'KTs': 1.0, 'K9s': 1.0,
        'K8s': 0.9, 'K7s': 0.8, 'K6s': 0.7, 'K5s': 0.6, 'K4s': 0.5, 'K3s': 0.5, 'K2s': 0.4,
        'QJs': 1.0, 'QTs': 1.0, 'Q9s': 0.9, 'Q8s': 0.8, 'Q7s': 0.6, 'Q6s': 0.5, 'Q5s': 0.4,
        'JTs': 1.0, 'J9s': 0.9, 'J8s': 0.8, 'J7s': 0.6, 'J6s': 0.5,
        'T9s': 1.0, 'T8s': 0.9, 'T7s': 0.7, 'T6s': 0.5,
        '98s': 1.0, '97s': 0.8, '96s': 0.6,
        '87s': 0.9, '86s': 0.7, '85s': 0.5,
        '76s': 0.9, '75s': 0.7,
        '65s': 0.8, '64s': 0.6,
        '54s': 0.7, '53s': 0.5,
        '43s': 0.5,
        'AKo': 1.0, 'AQo': 1.0, 'AJo': 1.0, 'ATo': 1.0,
        'A9o': 0.8, 'A8o': 0.6, 'A7o': 0.5, 'A6o': 0.4, 'A5o': 0.5, 'A4o': 0.4,
        'KQo': 1.0, 'KJo': 0.9, 'KTo': 0.8, 'K9o': 0.6,
        'QJo': 0.9, 'QTo': 0.7,
        'JTo': 0.8, 'J9o': 0.5,
        'T9o': 0.6,
        '98o': 0.5,
    },
    'SB': {
        'AA': 1.0, 'KK': 1.0, 'QQ': 1.0, 'JJ': 1.0, 'TT': 1.0,
        '99': 1.0, '88': 1.0, '77': 1.0, '66': 1.0, '55': 0.9,
        '44': 0.8, '33': 0.7, '22': 0.6,
        'AKs': 1.0, 'AQs': 1.0, 'AJs': 1.0, 'ATs': 1.0,
        'A9s': 1.0, 'A8s': 1.0, 'A7s': 1.0, 'A6s': 0.9,
        'A5s': 1.0, 'A4s': 1.0, 'A3s': 0.9, 'A2s': 0.8,
        'KQs': 1.0, 'KJs': 1.0, 'KTs': 1.0, 'K9s': 1.0,
        'K8s': 0.9, 'K7s': 0.8, 'K6s': 0.7, 'K5s': 0.7, 'K4s': 0.6, 'K3s': 0.5, 'K2s': 0.5,
        'QJs': 1.0, 'QTs': 1.0, 'Q9s': 1.0, 'Q8s': 0.9, 'Q7s': 0.7, 'Q6s': 0.6, 'Q5s': 0.5,
        'JTs': 1.0, 'J9s': 1.0, 'J8s': 0.8, 'J7s': 0.7, 'J6s': 0.5,
        'T9s': 1.0, 'T8s': 0.9, 'T7s': 0.7, 'T6s': 0.5,
        '98s': 1.0, '97s': 0.8, '96s': 0.6,
        '87s': 0.9, '86s': 0.7, '85s': 0.5,
        '76s': 0.9, '75s': 0.6,
        '65s': 0.8, '64s': 0.5,
        '54s': 0.7, '53s': 0.5,
        '43s': 0.5,
        'AKo': 1.0, 'AQo': 1.0, 'AJo': 1.0, 'ATo': 1.0,
        'A9o': 0.8, 'A8o': 0.7, 'A7o': 0.6, 'A6o': 0.5, 'A5o': 0.6, 'A4o': 0.5,
        'KQo': 1.0, 'KJo': 0.9, 'KTo': 0.8, 'K9o': 0.6, 'K8o': 0.5,
        'QJo': 0.9, 'QTo': 0.7, 'Q9o': 0.5,
        'JTo': 0.8, 'J9o': 0.5,
        'T9o': 0.6, 'T8o': 0.4,
        '98o': 0.5, '87o': 0.4,
    },
}

# BB facing a single raise: {hand_key: (call_freq, 3bet_freq)}  fold = 1 - call - 3bet
BB_VS_RAISE = {
    'AA': (0.0, 1.0), 'KK': (0.0, 1.0), 'QQ': (0.1, 0.9), 'JJ': (0.3, 0.7),
    'TT': (0.5, 0.5), '99': (0.7, 0.3), '88': (0.8, 0.2), '77': (0.9, 0.1),
    '66': (0.8, 0.0), '55': (0.7, 0.0), '44': (0.6, 0.0), '33': (0.5, 0.0), '22': (0.4, 0.0),
    'AKs': (0.1, 0.9), 'AQs': (0.3, 0.7), 'AJs': (0.5, 0.5), 'ATs': (0.6, 0.4),
    'A9s': (0.7, 0.2), 'A8s': (0.7, 0.1), 'A7s': (0.6, 0.1), 'A6s': (0.5, 0.1),
    'A5s': (0.6, 0.2), 'A4s': (0.6, 0.1), 'A3s': (0.5, 0.1), 'A2s': (0.5, 0.0),
    'KQs': (0.5, 0.5), 'KJs': (0.6, 0.4), 'KTs': (0.7, 0.2), 'K9s': (0.7, 0.1),
    'K8s': (0.6, 0.0), 'K7s': (0.5, 0.0), 'K6s': (0.4, 0.0),
    'QJs': (0.7, 0.3), 'QTs': (0.7, 0.2), 'Q9s': (0.6, 0.1), 'Q8s': (0.5, 0.0),
    'JTs': (0.8, 0.2), 'J9s': (0.7, 0.1), 'J8s': (0.5, 0.0),
    'T9s': (0.8, 0.1), 'T8s': (0.6, 0.0),
    '98s': (0.7, 0.0), '97s': (0.5, 0.0),
    '87s': (0.6, 0.0), '76s': (0.5, 0.0), '65s': (0.5, 0.0), '54s': (0.4, 0.0),
    'AKo': (0.2, 0.8), 'AQo': (0.4, 0.6), 'AJo': (0.6, 0.3), 'ATo': (0.7, 0.2),
    'A9o': (0.5, 0.0), 'A8o': (0.4, 0.0), 'A7o': (0.3, 0.0),
    'KQo': (0.6, 0.4), 'KJo': (0.6, 0.2), 'KTo': (0.6, 0.1),
    'K9o': (0.4, 0.0), 'K8o': (0.3, 0.0),
    'QJo': (0.6, 0.2), 'QTo': (0.5, 0.1), 'Q9o': (0.4, 0.0),
    'JTo': (0.6, 0.1), 'J9o': (0.4, 0.0),
    'T9o': (0.5, 0.0), '98o': (0.4, 0.0), '87o': (0.3, 0.0),
}

# Facing a raise from a non-BB position: (call_freq, 3bet_freq)
# Simplified - same table used for all positions/scenarios for MVP
FACING_RAISE_FREQ = {
    'AA': (0.0, 1.0), 'KK': (0.0, 1.0), 'QQ': (0.1, 0.9), 'JJ': (0.2, 0.8),
    'TT': (0.5, 0.5), '99': (0.7, 0.3), '88': (0.8, 0.1), '77': (0.8, 0.0),
    '66': (0.5, 0.0), '55': (0.4, 0.0), '44': (0.3, 0.0), '33': (0.2, 0.0), '22': (0.2, 0.0),
    'AKs': (0.1, 0.9), 'AQs': (0.3, 0.7), 'AJs': (0.5, 0.4), 'ATs': (0.6, 0.3),
    'A9s': (0.5, 0.2), 'A8s': (0.5, 0.1), 'A7s': (0.4, 0.1), 'A6s': (0.3, 0.1),
    'A5s': (0.4, 0.3), 'A4s': (0.4, 0.1), 'A3s': (0.3, 0.1), 'A2s': (0.3, 0.0),
    'KQs': (0.5, 0.4), 'KJs': (0.6, 0.2), 'KTs': (0.6, 0.1), 'K9s': (0.5, 0.0),
    'K8s': (0.3, 0.0), 'K7s': (0.2, 0.0),
    'QJs': (0.6, 0.2), 'QTs': (0.6, 0.1), 'Q9s': (0.5, 0.0),
    'JTs': (0.7, 0.1), 'J9s': (0.5, 0.0),
    'T9s': (0.6, 0.0), 'T8s': (0.4, 0.0),
    '98s': (0.5, 0.0), '97s': (0.3, 0.0),
    '87s': (0.4, 0.0), '76s': (0.3, 0.0), '65s': (0.3, 0.0),
    'AKo': (0.2, 0.8), 'AQo': (0.4, 0.5), 'AJo': (0.5, 0.3), 'ATo': (0.6, 0.1),
    'A9o': (0.4, 0.0), 'A8o': (0.3, 0.0),
    'KQo': (0.5, 0.3), 'KJo': (0.5, 0.1), 'KTo': (0.4, 0.0),
    'QJo': (0.5, 0.1), 'QTo': (0.3, 0.0),
    'JTo': (0.4, 0.0), 'J9o': (0.2, 0.0),
    'T9o': (0.3, 0.0),
}


def get_preflop_recommendation(hand_key, position, situation, raise_size_bb=2.5):
    """
    Return action probabilities dict with keys fold/call/raise/3bet.
    situation: 'open' | 'facing_raise' | 'bb_vs_raise'
    """
    if situation == 'open':
        freq = OPEN_RAISE_FREQ.get(position, {})
        raise_prob = freq.get(hand_key, 0.0)
        return {'fold': round(1 - raise_prob, 2), 'raise': round(raise_prob, 2),
                'raise_size': raise_size_bb, 'call': 0.0}

    if situation == 'bb_vs_raise':
        call_p, tbet_p = BB_VS_RAISE.get(hand_key, (0.0, 0.0))
        fold_p = max(0.0, 1.0 - call_p - tbet_p)
        return {'fold': round(fold_p, 2), 'call': round(call_p, 2),
                '3bet': round(tbet_p, 2), 'raise': 0.0}

    # facing_raise (non-BB)
    call_p, tbet_p = FACING_RAISE_FREQ.get(hand_key, (0.0, 0.0))
    fold_p = max(0.0, 1.0 - call_p - tbet_p)
    return {'fold': round(fold_p, 2), 'call': round(call_p, 2),
            '3bet': round(tbet_p, 2), 'raise': 0.0}


POSITIONS_ORDER = ['UTG', 'HJ', 'CO', 'BTN', 'SB', 'BB']

_AGGRESSIVE = ('raise', 'bet', '3bet', '4bet')
_KNOWN_ACTIONS = ('fold', 'check', 'call', 'raise', 'bet', 'post', 'limp', '3bet', '4bet')


def parse_action_history(text):
    """
    Parse free-text action history into structured entries.

    Accepts one action per line, e.g.::

        UTG raises 2.5
        HJ folds
        BB calls

    Returns a list of {'position', 'action', 'amount'} dicts. Lines that can't
    be understood are skipped (best-effort).
    """
    entries = []
    for raw in (text or '').replace(';', '\n').splitlines():
        line = raw.strip()
        if not line:
            continue
        pos = None
        action = None
        amount = 0.0
        for tok in line.replace(',', ' ').split():
            up = tok.upper()
            low = tok.lower().rstrip('s')  # raises->raise, folds->fold, calls->call
            if up in POSITIONS_ORDER and pos is None:
                pos = up
            elif low in _KNOWN_ACTIONS and action is None:
                action = low
            else:
                try:
                    amount = float(tok.replace('bb', '').replace('BB', ''))
                except ValueError:
                    pass
        if action is not None:
            entries.append({'position': pos, 'action': action, 'amount': amount})
    return entries


def infer_preflop_situation(action_history, hero_position):
    """
    From the preflop action *before* the hero, determine the spot.

    Returns (situation, n_raises, last_aggressor_position) where situation is
    one of 'open' | 'facing_raise' | 'bb_vs_raise'. n_raises counts voluntary
    raises (blinds excluded); 2+ means the hero is facing a 3-bet or more.
    """
    raises = [a for a in action_history
              if a.get('street', 'preflop') == 'preflop'
              and a.get('action') in _AGGRESSIVE]
    n_raises = len(raises)
    last_aggressor = raises[-1]['position'] if raises else None
    if n_raises == 0:
        return 'open', 0, None
    if hero_position == 'BB':
        return 'bb_vs_raise', n_raises, last_aggressor
    return 'facing_raise', n_raises, last_aggressor


def recommend_with_history(hand_key, hero_position, action_history,
                           raise_size_bb=2.5):
    """
    Preflop recommendation that accounts for the action so far.

    Returns (recommendation_dict, situation, note). For a 3-bet-or-more spot
    the base facing-raise range is tightened (calls become folds) since the
    simplified tables only model a single raise.
    """
    situation, n_raises, aggressor = infer_preflop_situation(
        action_history, hero_position)
    rec = get_preflop_recommendation(hand_key, hero_position, situation,
                                     raise_size_bb)

    if n_raises >= 2:
        # Facing a 3-bet+: shift the middle of the range towards folding.
        call = rec.get('call', 0.0)
        tbet = rec.get('3bet', 0.0)
        rec = {
            'fold': round(min(1.0, rec.get('fold', 0.0) + call * 0.6), 2),
            'call': round(call * 0.4, 2),
            '3bet': round(tbet, 2),
            'raise': 0.0,
        }

    if situation == 'open':
        note = 'First in — open-raise or fold.'
    elif n_raises >= 2:
        note = f"Facing a {n_raises + 1}-bet" + (
            f" from {aggressor}." if aggressor else '.')
    else:
        note = f"Facing a raise" + (
            f" from {aggressor}." if aggressor else '.')
    return rec, situation, note


def summarize_facing_bet(action_history, street):
    """Return the last aggressive action on `street` (a bet/raise the hero
    faces), or None if the hero can act with no bet in front."""
    on_street = [a for a in action_history if a.get('street') == street]
    for a in reversed(on_street):
        if a.get('action') in _AGGRESSIVE:
            return a
    return None
