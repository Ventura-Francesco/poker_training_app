"""Hand evaluation and equity calculation using the treys library."""
import random
from treys import Card, Evaluator, Deck

_evaluator = Evaluator()

RANK_CLASS_NAMES = {
    1: 'Straight Flush', 2: 'Four of a Kind', 3: 'Full House',
    4: 'Flush', 5: 'Straight', 6: 'Three of a Kind',
    7: 'Two Pair', 8: 'Pair', 9: 'High Card',
}


def parse_cards(card_strings):
    """Convert list of card strings like ['Ah', 'Kd'] to treys int list."""
    return [Card.new(c) for c in card_strings]


def evaluate_hand(hole_cards, board):
    """
    hole_cards: list of 2 card strings
    board: list of 3-5 card strings
    Returns (score, description) — lower score = stronger hand.
    """
    h = parse_cards(hole_cards)
    b = parse_cards(board)
    score = _evaluator.evaluate(b, h)
    rank_class = _evaluator.get_rank_class(score)
    desc = RANK_CLASS_NAMES.get(rank_class, 'Unknown')
    return score, desc


def calc_equity(hole_cards, board, n_opponents=1, n_sims=600):
    """Monte Carlo equity estimate. Returns float 0–1."""
    hero = parse_cards(hole_cards)
    known_ints = set(hero) | set(parse_cards(board))

    wins = 0.0
    valid = 0

    for _ in range(n_sims):
        # Build a fresh deck minus known cards
        deck_cards = [c for c in Deck().cards if c not in known_ints]
        random.shuffle(deck_cards)

        idx = 0
        remaining_board_count = 5 - len(board)

        # Check we have enough cards
        needed = remaining_board_count + n_opponents * 2
        if len(deck_cards) < needed:
            continue

        sim_board = parse_cards(board) + deck_cards[idx: idx + remaining_board_count]
        idx += remaining_board_count

        opp_scores = []
        for _ in range(n_opponents):
            opp = deck_cards[idx: idx + 2]
            idx += 2
            opp_scores.append(_evaluator.evaluate(sim_board, opp))

        hero_score = _evaluator.evaluate(sim_board, hero)
        best_opp = min(opp_scores)

        if hero_score < best_opp:
            wins += 1
        elif hero_score == best_opp:
            wins += 0.5
        valid += 1

    return round(wins / valid, 3) if valid > 0 else 0.5


def hand_description(hole_cards, board):
    """Returns a short string like 'Pair' or 'Flush'."""
    if len(board) < 3:
        return ''
    _, desc = evaluate_hand(hole_cards, board)
    return desc
