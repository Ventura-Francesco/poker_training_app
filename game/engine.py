"""Texas Hold'em game engine. All state is a plain JSON-serializable dict."""
import random

RANKS = '23456789TJQKA'
SUITS = 'hdcs'
POSITIONS_6MAX = ['BTN', 'SB', 'BB', 'UTG', 'HJ', 'CO']
STREETS = ['preflop', 'flop', 'turn', 'river']


def build_deck():
    return [r + s for r in RANKS for s in SUITS]


def new_game(n_players=6, stack_bb=100.0, hero_seat=0, bot_types=None,
             button=0, carry_stacks=None, starting_stack=None):
    """
    Create a fresh hand.

    `button` is the dealer seat; positions and blinds are assigned relative to
    it so the button can rotate between hands of a continuing session.
    hero_seat keeps the same seat across hands, so a rotating button changes
    hero's position each hand.
    bot_types: list of bot type strings for non-hero seats (seat order),
    length n_players-1.
    carry_stacks: optional list of per-seat stacks carried over from the
    previous hand. A player who can no longer cover a big blind is rebought to
    `starting_stack` (defaults to stack_bb).
    """
    if bot_types is None:
        bot_types = ['gto'] * (n_players - 1)
    if starting_stack is None:
        starting_stack = stack_bb

    deck = build_deck()
    random.shuffle(deck)

    players = []
    bot_idx = 0
    for i in range(n_players):
        offset = (i - button) % n_players
        pos = POSITIONS_6MAX[offset % 6]
        is_hero = (i == hero_seat)
        if carry_stacks is not None:
            stack = carry_stacks[i]
            if stack < 1.0:  # can't post a big blind — rebuy to starting stack
                stack = starting_stack
        else:
            stack = stack_bb
        players.append({
            'name': 'Hero' if is_hero else f'Bot ({pos})',
            'position': pos,
            'is_human': is_hero,
            'bot_type': None if is_hero else bot_types[bot_idx],
            'stack': stack,
            'hole_cards': [],
            'current_bet': 0.0,
            'is_active': True,
            'has_acted': False,
            'total_invested': 0.0,
        })
        if not is_hero:
            bot_idx += 1

    # Deal hole cards
    for player in players:
        player['hole_cards'] = [deck.pop(), deck.pop()]

    # Post blinds relative to the button
    sb_idx = (button + 1) % n_players
    bb_idx = (button + 2) % n_players
    _post_blind(players[sb_idx], 0.5)
    _post_blind(players[bb_idx], 1.0)

    first_actor = (bb_idx + 1) % n_players  # UTG (left of the big blind)

    action_history = [
        {'street': 'preflop', 'seat': sb_idx,
         'position': players[sb_idx]['position'], 'action': 'post',
         'amount': players[sb_idx]['current_bet']},
        {'street': 'preflop', 'seat': bb_idx,
         'position': players[bb_idx]['position'], 'action': 'post',
         'amount': players[bb_idx]['current_bet']},
    ]

    state = {
        'players': players,
        'deck': deck,
        'pot': sum(p['current_bet'] for p in players),
        'board': [],
        'street': 'preflop',
        'current_bet': players[bb_idx]['current_bet'],
        'action_on': first_actor,
        'dealer': button,
        'button': button,
        'n_players': n_players,
        'starting_stack': starting_stack,
        'is_complete': False,
        'winner': None,
        'messages': ['New hand dealt. Blinds posted (0.5 / 1.0 BB).'],
        'hand_result': None,
        'pending_decisions': [],
        'action_history': action_history,
    }
    return state


def next_hand(state, starting_stack=None):
    """
    Start the next hand of a continuing session: rotate the button one seat,
    carry over every player's stack, and keep the same seats and bot types.
    Hero therefore plays the next position.
    """
    n = state['n_players']
    prev_button = state.get('button', state.get('dealer', 0))
    new_button = (prev_button + 1) % n

    hero_seat = next(i for i, p in enumerate(state['players']) if p['is_human'])
    carry_stacks = [p['stack'] for p in state['players']]
    bot_types = [p['bot_type'] for i, p in enumerate(state['players'])
                 if i != hero_seat]

    if starting_stack is None:
        starting_stack = state.get('starting_stack', 100.0)

    return new_game(
        n_players=n,
        stack_bb=starting_stack,
        hero_seat=hero_seat,
        bot_types=bot_types,
        button=new_button,
        carry_stacks=carry_stacks,
        starting_stack=starting_stack,
    )


def _post_blind(player, amount):
    actual = min(amount, player['stack'])
    player['stack'] -= actual
    player['current_bet'] = actual
    player['total_invested'] += actual
    player['has_acted'] = False  # BB still gets to raise


def process_action(state, action, amount=0.0):
    """Apply one player action and return updated state. Mutates state in place."""
    idx = state['action_on']
    player = state['players'][idx]
    msg_parts = [f"{player['name']} ({player['position']})"]

    if action == 'fold':
        player['is_active'] = False
        player['has_acted'] = True
        msg_parts.append('folds')

    elif action == 'check':
        player['has_acted'] = True
        msg_parts.append('checks')

    elif action == 'call':
        to_call = state['current_bet'] - player['current_bet']
        actual = min(to_call, player['stack'])
        player['stack'] -= actual
        player['current_bet'] += actual
        player['total_invested'] += actual
        state['pot'] += actual
        player['has_acted'] = True
        msg_parts.append(f"calls {actual:.1f}")

    elif action in ('raise', 'bet'):
        # amount = total bet size in BB (absolute, not additional)
        total = max(amount, state['current_bet'] * 2)
        total = min(total, player['stack'] + player['current_bet'])
        additional = total - player['current_bet']
        player['stack'] -= additional
        player['current_bet'] = total
        player['total_invested'] += additional
        state['pot'] += additional
        state['current_bet'] = total
        player['has_acted'] = True
        # Others need to re-act
        for i, p in enumerate(state['players']):
            if i != idx and p['is_active']:
                p['has_acted'] = False
        verb = 'bets' if state['street'] != 'preflop' and state['current_bet'] == total else 'raises to'
        msg_parts.append(f"{verb} {total:.1f}")

    state['messages'].append(' '.join(msg_parts))
    state.setdefault('action_history', []).append({
        'street': state['street'],
        'seat': idx,
        'position': player['position'],
        'action': 'bet' if action == 'bet' else action,
        'amount': round(player['current_bet'], 2),
    })

    # Check if only one player remains active
    active = [p for p in state['players'] if p['is_active']]
    if len(active) == 1:
        _award_pot(state, [active[0]])
        return state

    # Advance to next player or next street
    if _betting_round_over(state):
        _advance_street(state)
    else:
        state['action_on'] = _next_active(state, idx)

    return state


def _betting_round_over(state):
    active = [p for p in state['players'] if p['is_active']]
    return all(
        p['has_acted'] and p['current_bet'] == state['current_bet']
        for p in active
    )


def _next_active(state, from_idx):
    n = state['n_players']
    for offset in range(1, n + 1):
        idx = (from_idx + offset) % n
        p = state['players'][idx]
        if p['is_active'] and not p['has_acted']:
            return idx
    return from_idx


def _advance_street(state):
    streets = STREETS
    current = state['street']
    if current == 'river':
        _showdown(state)
        return

    next_street = streets[streets.index(current) + 1]
    state['street'] = next_street

    # Deal board cards
    deck = state['deck']
    if next_street == 'flop':
        state['board'] += [deck.pop(), deck.pop(), deck.pop()]
    else:
        state['board'].append(deck.pop())

    board_str = ' '.join(state['board'])
    state['messages'].append(f"--- {next_street.capitalize()}: {board_str} ---")

    # Reset bets
    state['current_bet'] = 0.0
    for p in state['players']:
        p['current_bet'] = 0.0
        p['has_acted'] = False

    # Post-flop: first active player left of dealer (SB=1, BB=2, ...)
    state['action_on'] = _first_postflop_actor(state)


def _first_postflop_actor(state):
    n = state['n_players']
    dealer = state['dealer']
    for offset in range(1, n + 1):
        idx = (dealer + offset) % n
        if state['players'][idx]['is_active']:
            return idx
    return dealer


def _showdown(state):
    from treys import Card, Evaluator
    ev = Evaluator()
    board = [Card.new(c) for c in state['board']]

    active = [(i, p) for i, p in enumerate(state['players']) if p['is_active']]
    best_score = None
    winners = []
    for i, p in active:
        hand = [Card.new(c) for c in p['hole_cards']]
        score = ev.evaluate(board, hand)
        if best_score is None or score < best_score:
            best_score = score
            winners = [(i, p)]
        elif score == best_score:
            winners.append((i, p))

    _award_pot(state, [p for _, p in winners])

    # Reveal all hands
    for i, p in active:
        state['messages'].append(
            f"{p['name']} shows {' '.join(p['hole_cards'])}"
        )


def _award_pot(state, winners):
    share = state['pot'] / len(winners)
    for p in winners:
        p['stack'] += share
    names = ', '.join(p['name'] for p in winners)
    state['messages'].append(f"{names} wins {state['pot']:.1f} BB")
    state['is_complete'] = True
    state['winner'] = names
    state['hand_result'] = {
        'winner': names,
        'pot': state['pot'],
        'board': state['board'],
    }


def get_valid_actions(state):
    """Return list of valid actions for the current player."""
    idx = state['action_on']
    player = state['players'][idx]
    current_bet = state['current_bet']
    player_bet = player['current_bet']

    actions = ['fold']
    if current_bet == player_bet:
        actions.append('check')
    else:
        actions.append('call')
    if player['stack'] > 0:
        actions.append('raise')
    return actions


def safe_state_for_hero(state):
    """Return state with opponent hole cards hidden (for JSON to client)."""
    import copy
    s = copy.deepcopy(state)
    for p in s['players']:
        if not p['is_human']:
            p['hole_cards'] = ['??', '??']
    return s
