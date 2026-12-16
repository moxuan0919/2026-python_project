import random
from cards import CARD_COUNTS


def create_deck():
    deck = []

    for card, count in CARD_COUNTS.items():
        deck.extend([card] * count)

    return deck


def shuffle_deck(deck):
    random.shuffle(deck)


def draw_cards(deck, count, discard_pile=None):
    """先抽完現有的牌，再將棄牌洗回。兩堆都空時只回傳可抽的牌。"""
    if type(count) is not int or count < 0:
        raise ValueError("抽牌數必須是非負整數")

    drawn_cards = []

    for _ in range(count):
        if not deck:
            if not discard_pile:
                break
            deck.extend(discard_pile)
            discard_pile.clear()
            shuffle_deck(deck)

        drawn_cards.append(deck.pop())

    return drawn_cards


def validate_indices(hand, indices):
    """所有檢查通過後才能改動手牌。"""
    if not isinstance(indices, (list, tuple)) or not 1 <= len(indices) <= 4:
        raise ValueError("每次請選擇 1 至 4 張牌")
    if any(type(i) is not int for i in indices):
        raise ValueError("手牌位置必須是整數")

    if len(indices) != len(set(indices)):
        raise ValueError("不可重複選擇同一張卡牌")

    if any(i < 0 or i >= len(hand) for i in indices):
        raise ValueError("卡牌索引超出範圍")


def discard_cards(hand, discard_pile, indices):
    validate_indices(hand, indices)
    removed_cards = [hand[i] for i in indices]

    for i in sorted(indices, reverse=True):
        hand.pop(i)

    discard_pile.extend(removed_cards)

    return removed_cards


def refill_hand(deck, hand, hand_limit=8, discard_pile=None):
    """使用獨立函式時請傳入 discard_pile，才能回收棄牌。"""
    count = max(0, hand_limit - len(hand))

    hand.extend(draw_cards(deck, count, discard_pile))

    return hand


def initialize_deck(hand_limit=8):
    deck = create_deck()
    shuffle_deck(deck)

    hand = draw_cards(deck, hand_limit)
    discard_pile = []

    return deck, hand, discard_pile


def get_deck_count(deck):
    return len(deck)


def get_discard_count(discard_pile):
    return len(discard_pile)


class Deck:
    """管理抽牌堆與棄牌堆，手牌由 Game 持有。"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.draw_pile = create_deck()
        shuffle_deck(self.draw_pile)
        self.discard_pile = []

    def draw(self, count):
        return draw_cards(self.draw_pile, count, self.discard_pile)

    def discard(self, hand, indices):
        return discard_cards(hand, self.discard_pile, indices)

    def refill(self, hand, hand_limit=8):
        return refill_hand(self.draw_pile, hand, hand_limit, self.discard_pile)